"""WebSocket manager and PRD 06 /ws/v1/market-data streaming tests."""

from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from app.integrations.market_data.base_provider import StandardizedQuote
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.services.market_data.stream_coordinator import MarketStreamCoordinator


def test_websocket_connect_heartbeat_and_validation(client: TestClient) -> None:
    with client.websocket_connect("/ws/market/1?client_id=test-user") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "connected"
        assert connected["channel"] == "market:1"

        ws.send_json({"type": "ping"})
        pong = ws.receive_json()
        assert pong["type"] == "pong"

        ws.send_json({"type": "subscribe", "channel": "market:2"})
        sub = ws.receive_json()
        assert sub == {"type": "subscribed", "channel": "market:2"}

        ws.send_text("not-valid-json")
        err = ws.receive_json()
        assert err["type"] == "error"


def test_v1_market_data_ws_subscribe_isolation_and_errors(client: TestClient) -> None:
    assets = client.get("/api/v1/markets/assets", params={"page_size": 100}).json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    otc = next(a for a in assets if a["market_type"] == "OTC")

    with client.websocket_connect("/ws/v1/market-data?client_id=chart-u1") as ws:
        connected = ws.receive_json()
        assert connected["type"] == "connected"

        # Heartbeat
        ws.send_json({"action": "ping"})
        pong = ws.receive_json()
        assert pong["event"] == "pong"

        # Reject cross-market mismatch (BTC/USD LIVE requested as OTC)
        ws.send_json(
            {
                "action": "subscribe",
                "asset_id": btc["id"],
                "market_type": "OTC",
                "timeframe": "1m",
            }
        )
        mismatch = ws.receive_json()
        assert mismatch["event"] == "error"
        assert mismatch["code"] == "MARKET_TYPE_MISMATCH"

        # Reject unsupported sub-minute interval
        ws.send_json(
            {
                "action": "subscribe",
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "timeframe": "5s",
            }
        )
        subminute_err = ws.receive_json()
        assert subminute_err["event"] == "error"
        assert subminute_err["code"] == "UNSUPPORTED_TIMEFRAME"

        # Valid LIVE subscribe -> subscribed + status snapshot
        ws.send_json(
            {
                "action": "subscribe",
                "asset_id": btc["id"],
                "market_type": "LIVE",
                "timeframe": "5m",
            }
        )
        sub = ws.receive_json()
        assert sub["event"] == "subscribed"
        assert sub["symbol"] == "BTC/USD"
        assert sub["timeframe"] == "5m"
        st = ws.receive_json()
        assert st["event"] == "status"

        # Subscribe to OTC instrument -> honest UNAVAILABLE status
        ws.send_json(
            {
                "action": "subscribe",
                "asset_id": otc["id"],
                "market_type": "OTC",
                "timeframe": "1m",
            }
        )
        otc_sub = ws.receive_json()
        assert otc_sub["event"] == "subscribed"
        otc_status = ws.receive_json()
        assert otc_status["event"] == "status"
        assert otc_status["status"] == "UNAVAILABLE"

        # Unsubscribe
        ws.send_json(
            {
                "action": "unsubscribe",
                "asset_id": otc["id"],
                "market_type": "OTC",
                "timeframe": "1m",
            }
        )
        unsub = ws.receive_json()
        assert unsub["event"] == "unsubscribed"


@pytest.mark.asyncio
async def test_stream_coordinator_broadcasts_validated_quote_and_candle(
    client: TestClient, db_session
) -> None:
    from app.websockets.manager import ws_manager

    assets = client.get("/api/v1/markets/assets", params={"page_size": 100}).json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")
    coordinator = MarketStreamCoordinator(poll_interval_sec=1.0)

    mock_ws = AsyncMock()
    mock_ws.accept = AsyncMock()
    mock_ws.send_json = AsyncMock()

    mock_quote = StandardizedQuote(
        symbol="BTC/USD",
        category="CRYPTO",
        market_type="LIVE",
        provider="crypto_primary",
        price=Decimal("97250.00"),
        bid=Decimal("97249.00"),
        ask=Decimal("97251.00"),
        timestamp=datetime.now(timezone.utc),
    )

    conn_id = "test-stream-conn"
    channel = f"md:{btc['id']}:LIVE:1m"
    await ws_manager.connect(
        mock_ws,
        connection_id=conn_id,
        user_id="stream-u1",
        channel=channel,
    )

    try:
        with (
            patch(
                "app.services.market_data.stream_coordinator.get_session_factory",
                return_value=lambda: db_session,
            ),
            patch.object(db_session, "close", return_value=None),
            patch.object(
                CoinbasePublicCryptoProvider,
                "get_quote",
                new=AsyncMock(return_value=mock_quote),
            ),
        ):
            await coordinator.tick_once()
    finally:
        ws_manager.disconnect(conn_id)

    sent_payloads = [call.args[0] for call in mock_ws.send_json.call_args_list]
    quote_events = [p for p in sent_payloads if p.get("event") == "quote_update"]
    candle_events = [p for p in sent_payloads if p.get("event") == "candle_update"]
    assert len(quote_events) == 1
    assert Decimal(quote_events[0]["price"]) == Decimal("97250.00")
    assert len(candle_events) == 1
    assert candle_events[0]["timeframe"] == "1m"
    assert Decimal(candle_events[0]["close"]) == Decimal("97250.00")
