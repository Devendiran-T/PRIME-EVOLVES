"""Market data integration, validation, aggregation, sync, and LIVE/OTC separation tests."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.integrations.market_data.base_provider import (
    ProviderAssetSpec,
    StandardizedCandle,
    StandardizedQuote,
)
from app.integrations.market_data.candle_aggregator import (
    aggregate_candles,
    filter_and_sort_candles,
    validate_candle,
)
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.integrations.market_data.forex.adapter import ApiKeyGatedLiveProvider
from app.integrations.market_data.otc.adapter import AuthorizedOTCProvider
from app.integrations.market_data.provider_health import MarketDataQualityMonitor
from app.integrations.market_data.provider_registry import MarketDataProviderRegistry
from app.models.market import Asset
from app.services.market_data.asset_sync_service import AssetSyncService


def test_quote_validation_stale_duplicate_and_out_of_order() -> None:
    monitor = MarketDataQualityMonitor()
    now = datetime.now(timezone.utc)

    valid = StandardizedQuote(
        asset_id=1,
        symbol="BTC/USD",
        category="CRYPTO",
        market_type="LIVE",
        provider="crypto_primary",
        price=Decimal("95000.50"),
        bid=Decimal("95000.00"),
        ask=Decimal("95001.00"),
        timestamp=now,
    )
    res1 = monitor.validate_quote(valid, expected_market_type="LIVE")
    assert res1 is not None
    assert res1.is_stale is False

    # Cross-market rejection
    assert monitor.validate_quote(valid, expected_market_type="OTC") is None

    # Duplicate quote rejected
    assert monitor.validate_quote(valid, expected_market_type="LIVE") is None

    # Out-of-order quote rejected
    older = valid.model_copy(
        update={"timestamp": now - timedelta(seconds=5), "price": Decimal("94999.00")}
    )
    assert monitor.validate_quote(older, expected_market_type="LIVE") is None

    # Invalid negative / inverted spread rejected
    bad_spread = valid.model_copy(
        update={
            "timestamp": now + timedelta(seconds=1),
            "bid": Decimal("100"),
            "ask": Decimal("99"),
        }
    )
    assert monitor.validate_quote(bad_spread, expected_market_type="LIVE") is None

    # Stale quote flagged
    stale_quote = valid.model_copy(
        update={
            "asset_id": 99,
            "timestamp": now - timedelta(minutes=10),
        }
    )
    stale_res = monitor.validate_quote(stale_quote, expected_market_type="LIVE")
    assert stale_res is not None
    assert stale_res.is_stale is True
    assert stale_res.status == "STALE"


def test_candle_validation_and_1m_to_2m_aggregation() -> None:
    t0 = datetime(2026, 12, 6, 10, 0, tzinfo=timezone.utc)
    t1 = datetime(2026, 12, 6, 10, 1, tzinfo=timezone.utc)

    c1 = StandardizedCandle(
        asset_id=1,
        market_type="LIVE",
        timeframe="1m",
        time=t0,
        open=Decimal("100"),
        high=Decimal("105"),
        low=Decimal("99"),
        close=Decimal("103"),
        volume=Decimal("10"),
        provider="crypto_primary",
    )
    c2 = StandardizedCandle(
        asset_id=1,
        market_type="LIVE",
        timeframe="1m",
        time=t1,
        open=Decimal("103"),
        high=Decimal("108"),
        low=Decimal("102"),
        close=Decimal("107"),
        volume=Decimal("15"),
        provider="crypto_primary",
    )
    invalid = StandardizedCandle(
        asset_id=1,
        market_type="LIVE",
        timeframe="1m",
        time=t1 + timedelta(minutes=1),
        open=Decimal("100"),
        high=Decimal("95"),  # invalid: high < open
        low=Decimal("90"),
        close=Decimal("92"),
        provider="crypto_primary",
    )

    assert validate_candle(c1) is True
    assert validate_candle(invalid) is False

    filtered = filter_and_sort_candles([c2, invalid, c1])
    assert [c.time for c in filtered] == [t0, t1]

    agg = aggregate_candles(filtered, "2m")
    assert len(agg) == 1
    assert agg[0].open == Decimal("100")
    assert agg[0].high == Decimal("108")
    assert agg[0].low == Decimal("99")
    assert agg[0].close == Decimal("107")
    assert agg[0].volume == Decimal("25")

    # Cannot aggregate across different market types
    otc_candle = c2.model_copy(update={"market_type": "OTC"})
    with pytest.raises(ValueError):
        aggregate_candles([c1, otc_candle], "2m")


@pytest.mark.asyncio
async def test_provider_isolation_and_api_key_gating() -> None:
    registry = MarketDataProviderRegistry()
    # LIVE provider cannot be retrieved as OTC and vice versa
    assert registry.get("crypto_primary", required_market_type="OTC") is None
    assert registry.get("otc_authorized_primary", required_market_type="LIVE") is None

    forex = ApiKeyGatedLiveProvider(
        code="live_forex_primary",
        name="Forex",
        category_scope="FOREX",
        api_key="your_forex_provider_api_key",
        provider_name="",
        default_specs=[],
    )
    assert await forex.connect() is False
    assert await forex.get_quote("EUR/USD") is None
    assert await forex.get_historical_candles("EUR/USD", "1m") == []

    otc = AuthorizedOTCProvider()
    assert await otc.connect() is False
    assert await otc.get_quote("EUR/USD-OTC") is None


@pytest.mark.asyncio
async def test_asset_synchronization_preserves_ids_and_marks_unavailable(
    db_session: Session,
) -> None:
    registry = MarketDataProviderRegistry()
    provider = registry.get("crypto_primary")
    assert provider is not None

    # Mock provider returning only BTC/USD (ETH/USD removed -> should become UNAVAILABLE)
    with patch.object(
        provider,
        "get_supported_assets",
        new=AsyncMock(
            return_value=[
                ProviderAssetSpec(
                    provider_symbol="BTC-USD",
                    symbol="BTC/USD",
                    display_name="Bitcoin / USD",
                    category_code="CRYPTO",
                    market_type="LIVE",
                    base_currency="BTC",
                    quote_currency="USD",
                    price_precision=2,
                ),
                ProviderAssetSpec(
                    provider_symbol="SOL-USD",
                    symbol="SOL/USD",
                    display_name="Solana / USD",
                    category_code="CRYPTO",
                    market_type="LIVE",
                    base_currency="SOL",
                    quote_currency="USD",
                    price_precision=2,
                ),
            ]
        ),
    ):
        result = await AssetSyncService(db_session, registry).sync_provider(
            "crypto_primary"
        )
        assert result.added >= 1

    sol = db_session.scalar(select(Asset).where(Asset.symbol == "SOL/USD"))
    eth = db_session.scalar(select(Asset).where(Asset.symbol == "ETH/USD"))
    assert sol is not None
    assert eth is not None
    assert eth.status == "UNAVAILABLE"
    assert eth.is_tradable is False


def test_market_data_endpoints_and_separation(
    client: TestClient, db_session: Session
) -> None:
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    otc = next(a for a in assets if a["market_type"] == "OTC")

    # Mock Coinbase provider quote & candles so tests run deterministically offline
    mock_quote = StandardizedQuote(
        symbol="BTC/USD",
        category="CRYPTO",
        market_type="LIVE",
        provider="crypto_primary",
        price=Decimal("96123.45"),
        bid=Decimal("96120.00"),
        ask=Decimal("96125.00"),
        timestamp=datetime.now(timezone.utc),
    )
    mock_candles = [
        StandardizedCandle(
            market_type="LIVE",
            timeframe="1m",
            time=datetime.now(timezone.utc) - timedelta(minutes=2),
            open=Decimal("96000"),
            high=Decimal("96100"),
            low=Decimal("95950"),
            close=Decimal("96050"),
            volume=Decimal("12.5"),
            provider="crypto_primary",
        )
    ]

    with (
        patch.object(
            CoinbasePublicCryptoProvider, "get_quote", new=AsyncMock(return_value=mock_quote)
        ),
        patch.object(
            CoinbasePublicCryptoProvider,
            "get_historical_candles",
            new=AsyncMock(return_value=mock_candles),
        ),
    ):
        q_resp = client.get(f"/api/v1/markets/assets/{btc['id']}/quote")
        assert q_resp.status_code == 200
        assert Decimal(q_resp.json()["price"]) == Decimal("96123.45")
        assert q_resp.json()["market_type"] == "LIVE"

        c_resp = client.get(
            f"/api/v1/markets/assets/{btc['id']}/candles",
            params={"timeframe": "1m", "limit": 50},
        )
        assert c_resp.status_code == 200
        assert len(c_resp.json()["candles"]) == 1

    # Cross-market type query rejected
    cross_resp = client.get(
        f"/api/v1/markets/assets/{btc['id']}/quote",
        params={"market_type": "OTC"},
    )
    assert cross_resp.status_code == 422

    # OTC remains unavailable without authorized feed
    otc_quote = client.get(f"/api/v1/markets/assets/{otc['id']}/quote")
    assert otc_quote.status_code == 200
    assert otc_quote.json()["status"] == "UNAVAILABLE"
    assert otc_quote.json()["price"] is None

    # Asset status & provider status endpoints
    st_resp = client.get(f"/api/v1/markets/assets/{btc['id']}/status")
    assert st_resp.status_code == 200
    assert st_resp.json()["session_status"] == "OPEN"

    prov_resp = client.get("/api/v1/markets/providers/status")
    assert prov_resp.status_code == 200
    assert len(prov_resp.json()) >= 6


def test_prd06_market_data_endpoints_timeframes_and_preferences(
    client: TestClient,
) -> None:
    assets = client.get("/api/v1/markets/assets", params={"page_size": 100}).json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    # Timeframes catalog marks sub-minute disabled unless supported
    tf_resp = client.get("/api/v1/market-data/timeframes", params={"asset_id": btc["id"]})
    assert tf_resp.status_code == 200
    tf_map = {t["id"]: t for t in tf_resp.json()}
    assert tf_map["5s"]["available"] is False
    assert tf_map["1m"]["available"] is True
    assert tf_map["30m"]["available"] is True
    assert tf_map["4h"]["available"] is True
    assert tf_map["1d"]["available"] is True
    assert tf_map["1w"]["available"] is True

    # Unsupported sub-minute timeframe history rejected cleanly
    bad_tf = client.get(
        f"/api/v1/market-data/history/{btc['id']}",
        params={"market_type": "LIVE", "timeframe": "5s"},
    )
    assert bad_tf.status_code == 422

    # Market data status summary
    status_resp = client.get("/api/v1/market-data/status")
    assert status_resp.status_code == 200
    assert status_resp.json()["otc_available"] is False

    # Unauthenticated chart preferences rejected
    assert client.get("/api/v1/market-data/preferences").status_code == 401

    # Register & authenticate to test chart preference persistence
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Chart Pref User",
            "email": "chartpref@example.com",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201
    token = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": token}).status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "chartpref@example.com", "password": "StrongPass!123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}

    get_def = client.get("/api/v1/market-data/preferences", headers=headers)
    assert get_def.status_code == 200
    assert get_def.json()["chart_type"] == "candlestick"
    assert get_def.json()["display_timezone"] == "UTC"

    put_resp = client.put(
        "/api/v1/market-data/preferences",
        headers=headers,
        json={
            "selected_asset_id": btc["id"],
            "selected_market_type": "LIVE",
            "chart_type": "area",
            "timeframe": "15m",
            "display_timezone": "Asia/Kolkata",
            "show_grid": False,
            "up_color": "#D6A94F",
        },
    )
    assert put_resp.status_code == 200
    body = put_resp.json()
    assert body["chart_type"] == "area"
    assert body["display_timezone"] == "Asia/Kolkata"
    assert body["show_grid"] is False
    assert body["up_color"] == "#D6A94F"

    # Re-fetch confirms DB persistence
    reloaded = client.get("/api/v1/market-data/preferences", headers=headers)
    assert reloaded.status_code == 200
    assert reloaded.json()["chart_type"] == "area"
    assert reloaded.json()["display_timezone"] == "Asia/Kolkata"

