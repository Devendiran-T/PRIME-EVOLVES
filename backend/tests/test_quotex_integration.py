"""PyQuotex integration, adapter, LIVE/OTC separation, safety, and FastAPI endpoint tests."""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ValidationException
from app.integrations.execution.base import NormalizedExecutionRequest
from app.integrations.quotex.client_manager import QuotexConnectionManager
from app.integrations.quotex.execution_adapter import QuotexExecutionAdapter
from app.integrations.quotex.market_data_adapter import QuotexMarketDataProvider
from app.integrations.quotex.timeframe_mapper import map_timeframe_to_seconds
from app.models.market import Asset, AssetCategory, MarketProvider, ProviderAsset
from app.models.user import UserRole
from app.services.authentication.auth_service import login_attempt_tracker


def _create_user(
    client: TestClient,
    db_session: Session,
    email: str,
    *,
    make_admin: bool = False,
) -> tuple[int, str]:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "Quotex Tester",
            "email": email,
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "United Kingdom",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201, reg.text
    uid = reg.json()["user_id"]
    tok = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": tok}).status_code == 200

    if make_admin:
        db_session.add(UserRole(user_id=uid, role_name="ADMIN", status="ACTIVE"))
        db_session.commit()

    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "StrongPass!123"},
    )
    assert login.status_code == 200
    return uid, login.json()["access_token"]


def _make_mock_quotex_client() -> MagicMock:
    client = MagicMock()
    client.api = SimpleNamespace(listinfodata={})
    client.set_account_mode = MagicMock()
    client.connect = AsyncMock(return_value=(True, "Connected"))
    client.check_connect = AsyncMock(return_value=True)
    client.close = AsyncMock(return_value=True)
    client.get_balance = AsyncMock(return_value=10000.50)
    client.get_instruments = AsyncMock(
        return_value=[
            [1, "EURUSD", "EUR/USD\n", 85],
            [2, "EURUSD_otc", "EUR/USD (OTC)\n", 90],
            [3, "BTCUSD", "BTC/USD\n", 80],
        ]
    )
    client.check_asset_open = AsyncMock(
        side_effect=lambda sym: ([1, sym, sym, 85], (1, sym, True))
    )
    client.get_realtime_price = AsyncMock(
        return_value=[{"price": 1.08542, "time": 1700000000}]
    )
    client.start_realtime_price = AsyncMock(return_value={})
    client.get_candles = AsyncMock(
        return_value=[
            {
                "time": 1700000000,
                "open": 1.0850,
                "high": 1.0860,
                "low": 1.0845,
                "close": 1.0855,
                "volume": 120,
            }
        ]
    )
    client.buy = AsyncMock(return_value=(True, {"id": "qx-order-991"}))
    client.get_trader_history = AsyncMock(
        return_value={"data": [{"id": "qx-order-991", "asset": "EURUSD", "amount": 10}]}
    )
    return client


def test_pyquotex_package_import() -> None:
    import pyquotex
    from pyquotex.qxtypes import ReconnectPolicy
    from pyquotex.stable_api import Quotex
    from pyquotex.utils.account_type import AccountType

    assert pyquotex is not None
    assert Quotex is not None
    assert AccountType.DEMO == 1
    assert ReconnectPolicy is not None


def test_timeframe_mapping() -> None:
    assert map_timeframe_to_seconds("5s") == 5
    assert map_timeframe_to_seconds("1m") == 60
    assert map_timeframe_to_seconds("1h") == 3600
    assert map_timeframe_to_seconds("1d") == 86400
    with pytest.raises(ValidationException):
        map_timeframe_to_seconds("1w")


@pytest.mark.asyncio
async def test_connection_recovery_and_demo_balance(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "quotex_enabled", True)
    monkeypatch.setattr(settings, "quotex_email", "demo@example.com")
    monkeypatch.setattr(settings, "quotex_password", "secret_pass_123")

    mock_client = _make_mock_quotex_client()
    manager = QuotexConnectionManager()
    monkeypatch.setattr(manager, "_build_client", lambda: mock_client)

    assert await manager.connect() is True
    mock_client.set_account_mode.assert_called_with("PRACTICE")

    # Never expose credentials in status summary
    summary = manager.get_status_summary()
    assert summary["connected"] is True
    assert summary["account_mode"] == "PRACTICE"
    assert "demo@example.com" not in str(summary)
    assert "secret_pass_123" not in str(summary)

    # Demo balance retrieval
    balance = await manager.get_demo_balance()
    assert balance == Decimal("10000.5")

    # Simulate dropped connection -> recovery
    mock_client.check_connect = AsyncMock(side_effect=[False, True])
    assert await manager.check_health() is True
    assert manager.reconnect_count == 1


@pytest.mark.asyncio
async def test_market_data_strict_live_otc_separation(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "quotex_enabled", True)
    monkeypatch.setattr(settings, "quotex_email", "demo@example.com")
    monkeypatch.setattr(settings, "quotex_password", "secret_pass_123")
    monkeypatch.setattr(settings, "quotex_otc_enabled", False)

    mock_client = _make_mock_quotex_client()
    manager = QuotexConnectionManager()
    monkeypatch.setattr(manager, "_build_client", lambda: mock_client)
    await manager.connect()

    live_provider = QuotexMarketDataProvider(
        code="quotex_live", market_type="LIVE", manager=manager
    )
    otc_provider = QuotexMarketDataProvider(
        code="quotex_otc", market_type="OTC", manager=manager
    )

    # LIVE provider only returns non-OTC assets
    live_assets = await live_provider.get_supported_assets()
    assert {a.provider_symbol for a in live_assets} == {"EURUSD", "BTCUSD"}

    # LIVE provider rejects OTC symbol quote & candles
    assert await live_provider.get_quote("EURUSD_otc") is None
    assert await live_provider.get_historical_candles("EURUSD_otc", "1m") == []

    # LIVE provider returns Decimal quote & UTC candles for LIVE symbol
    quote = await live_provider.get_quote("EURUSD")
    assert quote is not None
    assert quote.price == Decimal("1.08542")
    assert quote.market_type == "LIVE"
    assert quote.timestamp.tzinfo == timezone.utc

    candles = await live_provider.get_historical_candles("EURUSD", "1m", limit=10)
    assert len(candles) == 1
    assert candles[0].open == Decimal("1.085")
    assert candles[0].market_type == "LIVE"

    # OTC provider is disabled when quotex_otc_enabled=False
    assert await otc_provider.authenticate() is False
    assert await otc_provider.get_quote("EURUSD_otc") is None

    # When OTC enabled, OTC provider ONLY serves _otc symbols
    monkeypatch.setattr(settings, "quotex_otc_enabled", True)
    assert await otc_provider.get_quote("EURUSD") is None
    otc_quote = await otc_provider.get_quote("EURUSD_otc")
    assert otc_quote is not None
    assert otc_quote.market_type == "OTC"


@pytest.mark.asyncio
async def test_execution_adapter_safety_and_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = get_settings()
    monkeypatch.setattr(settings, "quotex_enabled", True)
    monkeypatch.setattr(settings, "quotex_email", "demo@example.com")
    monkeypatch.setattr(settings, "quotex_password", "secret_pass_123")

    mock_client = _make_mock_quotex_client()
    manager = QuotexConnectionManager()
    monkeypatch.setattr(manager, "_build_client", lambda: mock_client)
    adapter = QuotexExecutionAdapter(manager=manager)

    # Production execution must always be blocked
    prod_resp = await adapter.submit_order(
        NormalizedExecutionRequest(
            provider_symbol="EURUSD",
            market_mode="LIVE",
            environment="PRODUCTION",
            direction="CALL",
            amount=Decimal("10"),
            expiry_seconds=60,
            idempotency_key="prod-block-1",
        )
    )
    assert prod_resp.accepted is False
    assert prod_resp.error_code == "PRODUCTION_EXECUTION_BLOCKED"

    # Valid sandbox/demo execution
    demo_resp = await adapter.submit_order(
        NormalizedExecutionRequest(
            provider_symbol="EURUSD",
            market_mode="LIVE",
            environment="SANDBOX",
            direction="CALL",
            amount=Decimal("10"),
            expiry_seconds=60,
            idempotency_key="demo-ok-1",
        )
    )
    assert demo_resp.accepted is True
    assert demo_resp.status == "ACCEPTED"
    assert demo_resp.provider_order_id == "qx-order-991"

    # Order status & trade history
    status_resp = await adapter.get_order_status("qx-order-991")
    assert status_resp.accepted is True
    history = await adapter.get_trade_history(page_number=1)
    assert len(history) == 1
    assert history[0]["id"] == "qx-order-991"


def test_quotex_fastapi_endpoints_and_idempotency(
    client: TestClient, db_session: Session, monkeypatch: pytest.MonkeyPatch
) -> None:
    _u1, user_tok = _create_user(client, db_session, "qx_user@example.com")
    _adm, admin_tok = _create_user(
        client, db_session, "qx_admin@example.com", make_admin=True
    )
    uh = {"Authorization": f"Bearer {user_tok}"}
    ah = {"Authorization": f"Bearer {admin_tok}"}

    # Unauthenticated access rejected
    assert client.get("/api/v1/providers/quotex/status").status_code == 401

    # Non-admin cannot trigger connect
    assert client.post("/api/v1/providers/quotex/connect", headers=uh).status_code == 403

    settings = get_settings()
    monkeypatch.setattr(settings, "quotex_enabled", False)

    # Status endpoint works when disabled without exposing credentials
    status_resp = client.get("/api/v1/providers/quotex/status", headers=uh)
    assert status_resp.status_code == 200
    assert status_resp.json()["account_mode"] == "PRACTICE"

    # Wire mock manager/adapter for endpoint verification
    monkeypatch.setattr(settings, "quotex_enabled", True)
    monkeypatch.setattr(settings, "quotex_email", "demo@example.com")
    monkeypatch.setattr(settings, "quotex_password", "secret_pass_123")

    from app.integrations.market_data.provider_registry import get_market_data_registry
    from app.integrations.quotex.client_manager import get_quotex_connection_manager

    mock_client = _make_mock_quotex_client()
    mgr = get_quotex_connection_manager()
    monkeypatch.setattr(mgr, "_client", None)
    monkeypatch.setattr(mgr, "_connected", False)
    monkeypatch.setattr(mgr, "_authenticated", False)
    monkeypatch.setattr(mgr, "_build_client", lambda: mock_client)

    conn_resp = client.post("/api/v1/providers/quotex/connect", headers=ah)
    assert conn_resp.status_code == 200
    assert conn_resp.json()["connected"] is True

    acct_resp = client.get("/api/v1/providers/quotex/account", headers=uh)
    assert acct_resp.status_code == 200
    assert acct_resp.json()["demo_balance"] == "10000.5"

    # Inject manager into registered quotex_live provider for endpoint calls
    qx_live = get_market_data_registry().get("quotex_live", required_market_type="LIVE")
    assert qx_live is not None
    monkeypatch.setattr(qx_live, "_manager", mgr)

    assets_resp = client.get("/api/v1/providers/quotex/assets?market_type=LIVE", headers=uh)
    assert assets_resp.status_code == 200
    assert {a["provider_symbol"] for a in assets_resp.json()} == {"EURUSD", "BTCUSD"}

    quote_resp = client.get(
        "/api/v1/providers/quotex/quote?symbol=EURUSD&market_type=LIVE", headers=uh
    )
    assert quote_resp.status_code == 200
    assert Decimal(str(quote_resp.json()["price"])) == Decimal("1.08542")

    candles_resp = client.get(
        "/api/v1/providers/quotex/candles?symbol=EURUSD&market_type=LIVE&timeframe=1m",
        headers=uh,
    )
    assert candles_resp.status_code == 200
    assert len(candles_resp.json()) == 1

    history_resp = client.get("/api/v1/providers/quotex/history", headers=uh)
    assert history_resp.status_code == 200
    assert history_resp.json()["total"] == 1

    # Duplicate request prevention via /api/v1/paper/orders idempotency_key
    from sqlalchemy import select

    cat = db_session.scalar(select(AssetCategory).where(AssetCategory.code == "FOREX"))
    if cat is None:
        cat = AssetCategory(code="FOREX", name="Forex", sort_order=1, status="ACTIVE")
        db_session.add(cat)
        db_session.flush()
    prov = MarketProvider(
        code="quotex_live",
        name="Quotex Live",
        category_scope="MULTI",
        market_type="LIVE",
        provider_type="BROKER",
        environment="SANDBOX",
        is_enabled=True,
        execution_enabled=False,
    )
    db_session.add(prov)
    db_session.flush()
    asset = Asset(
        category_id=cat.id,
        symbol="EUR/USD-QX",
        display_name="EUR/USD Quotex",
        market_type="LIVE",
        is_active=True,
        is_tradable=True,
        payout_percentage=Decimal("85.00"),
    )
    db_session.add(asset)
    db_session.flush()
    db_session.add(
        ProviderAsset(
            provider_id=prov.id,
            asset_id=asset.id,
            provider_symbol="EURUSD",
            is_primary=True,
            status="ACTIVE",
        )
    )
    db_session.commit()

    order_payload = {
        "asset_id": asset.id,
        "market_mode": "LIVE",
        "environment": "SANDBOX",
        "order_type": "FIXED_EXPIRY",
        "direction": "CALL",
        "amount": "10.00",
        "expiry_seconds": 60,
        "idempotency_key": "qx-idem-key-001",
    }
    first = client.post("/api/v1/paper/orders", headers=uh, json=order_payload)
    assert first.status_code == 201, first.text
    second = client.post("/api/v1/paper/orders", headers=uh, json=order_payload)
    assert second.status_code == 201, second.text
    assert first.json()["id"] == second.json()["id"]
    assert first.json()["provider_order_id"] == "qx-order-991"


def test_coinbase_symbol_normalization() -> None:
    from app.integrations.market_data.crypto.adapter import _normalize_coinbase_symbol

    assert _normalize_coinbase_symbol("BTCUSD") == "BTC-USD"
    assert _normalize_coinbase_symbol("ETH/USD") == "ETH-USD"
    assert _normalize_coinbase_symbol("BTC-USD") == "BTC-USD"
    assert _normalize_coinbase_symbol("SOLUSDT") == "SOL-USDT"
