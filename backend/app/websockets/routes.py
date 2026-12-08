"""WebSocket endpoints for market data, account updates, and trade events."""

import json
from datetime import datetime, timezone
from uuid import uuid4

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.database import get_db, get_session_factory
from app.core.logging import get_logger
from app.integrations.market_data.candle_aggregator import TIMEFRAME_SECONDS
from app.repositories.market_repository import MarketRepository
from app.services.market_data.market_data_service import MarketDataService
from app.websockets.manager import ws_manager

logger = get_logger(__name__)

ws_router = APIRouter()


async def _serve_channel(websocket: WebSocket, channel: str) -> None:
    connection_id = str(uuid4())
    user_id = websocket.query_params.get("client_id", "anonymous")
    accepted = await ws_manager.connect(
        websocket,
        connection_id=connection_id,
        user_id=user_id,
        channel=channel,
    )
    if not accepted:
        return

    try:
        while True:
            raw_message = await websocket.receive_text()
            await ws_manager.handle_client_message(connection_id, raw_message)
    except WebSocketDisconnect:
        ws_manager.disconnect(connection_id)
    except Exception as exc:  # noqa: BLE001
        logger.error("WebSocket error on channel %s: %s", channel, exc)
        ws_manager.disconnect(connection_id)


@ws_router.websocket("/ws/market/{asset_id}")
async def market_ws(websocket: WebSocket, asset_id: int) -> None:
    """Real-time market data stream channel."""
    if asset_id <= 0:
        await websocket.close(code=1008, reason="Invalid asset_id")
        return
    await _serve_channel(websocket, f"market:{asset_id}")


@ws_router.websocket("/ws/account/{account_id}")
async def account_ws(websocket: WebSocket, account_id: int) -> None:
    """Real-time account balance and state channel foundation."""
    await _serve_channel(websocket, f"account:{account_id}")


@ws_router.websocket("/ws/trades/{account_id}")
async def trades_ws(websocket: WebSocket, account_id: int) -> None:
    """Real-time trade execution and settlement channel with account ownership check."""
    if account_id <= 0:
        await websocket.close(code=1008, reason="Invalid account_id")
        return

    token = websocket.query_params.get("token")
    if token:
        from app.core.database import get_session_factory
        from app.core.security import decode_access_token
        from app.models.account import Account

        try:
            payload = decode_access_token(token)
            user_id = int(payload["sub"])
        except Exception:  # noqa: BLE001
            await websocket.close(code=1008, reason="Invalid authentication token")
            return

        db = get_session_factory()()
        try:
            acc = db.get(Account, account_id)
            if acc is None or acc.user_id != user_id:
                await websocket.close(code=1008, reason="Unauthorized account")
                return
        finally:
            db.close()

    await _serve_channel(websocket, f"trades:{account_id}")


@ws_router.websocket("/ws/wallet/{user_id}")
async def wallet_ws(websocket: WebSocket, user_id: int) -> None:
    """Authenticated real-time virtual DEMO wallet channel isolated per user."""
    if user_id <= 0:
        await websocket.close(code=1008, reason="Invalid user_id")
        return

    token = websocket.query_params.get("token")
    if not token:
        await websocket.close(code=1008, reason="Authentication token required")
        return

    from app.core.security import decode_access_token

    try:
        payload = decode_access_token(token)
        token_user_id = int(payload["sub"])
    except Exception:  # noqa: BLE001
        await websocket.close(code=1008, reason="Invalid authentication token")
        return

    if token_user_id != user_id:
        await websocket.close(code=1008, reason="Unauthorized wallet channel")
        return

    await _serve_channel(websocket, f"wallet:{user_id}")


async def _handle_v1_market_data_action(
    connection_id: str, raw_message: str, db: Session
) -> None:
    try:
        payload = json.loads(raw_message)
    except json.JSONDecodeError:
        await ws_manager.send_json(
            connection_id,
            {"event": "error", "code": "INVALID_JSON", "message": "Invalid JSON message."},
        )
        return

    if not isinstance(payload, dict):
        await ws_manager.send_json(
            connection_id,
            {"event": "error", "code": "INVALID_PAYLOAD", "message": "JSON object required."},
        )
        return

    action = payload.get("action") or payload.get("type")
    if not isinstance(action, str):
        await ws_manager.send_json(
            connection_id,
            {"event": "error", "code": "MISSING_ACTION", "message": "Action field is required."},
        )
        return

    if action == "ping":
        ws_manager.touch_heartbeat(connection_id)
        await ws_manager.send_json(
            connection_id,
            {"event": "pong", "type": "pong", "timestamp": datetime.now(timezone.utc).isoformat()},
        )
        return

    if action in {"subscribe", "change_market_type"}:
        raw_asset_id = payload.get("asset_id")
        market_type = str(payload.get("market_type") or "LIVE").upper()
        timeframe = str(payload.get("timeframe") or "1m")

        try:
            asset_id = int(raw_asset_id)
        except (TypeError, ValueError):
            asset_id = 0

        if asset_id <= 0:
            await ws_manager.send_json(
                connection_id,
                {"event": "error", "code": "INVALID_ASSET_ID", "message": "Positive asset_id required."},
            )
            return

        if market_type not in {"LIVE", "OTC"}:
            await ws_manager.send_json(
                connection_id,
                {"event": "error", "code": "INVALID_MARKET_TYPE", "message": "market_type must be LIVE or OTC."},
            )
            return

        if timeframe not in TIMEFRAME_SECONDS:
            await ws_manager.send_json(
                connection_id,
                {"event": "error", "code": "UNSUPPORTED_TIMEFRAME", "message": f"Unsupported timeframe '{timeframe}'."},
            )
            return

        asset = MarketRepository(db).get_asset_by_id(asset_id)
        if asset is None:
            await ws_manager.send_json(
                connection_id,
                {"event": "error", "code": "ASSET_NOT_FOUND", "message": f"Asset {asset_id} not found."},
            )
            return
        if asset.market_type != market_type:
            await ws_manager.send_json(
                connection_id,
                {
                    "event": "error",
                    "code": "MARKET_TYPE_MISMATCH",
                    "message": f"{asset.symbol} is {asset.market_type}, not {market_type}. Cross-market substitution prohibited.",
                },
            )
            return
        if timeframe in {"5s", "15s", "30s"} and timeframe not in (asset.supported_timeframes or []):
            await ws_manager.send_json(
                connection_id,
                {
                    "event": "error",
                    "code": "UNSUPPORTED_TIMEFRAME",
                    "message": f"Timeframe '{timeframe}' requires a sub-minute tick feed not available for {asset.symbol}.",
                },
            )
            return

        ws_manager.unsubscribe_prefix(connection_id, "md:")
        channel = f"md:{asset_id}:{market_type}:{timeframe}"
        ws_manager.subscribe(connection_id, channel)
        await ws_manager.send_json(
            connection_id,
            {
                "event": "subscribed",
                "channel": channel,
                "asset_id": asset_id,
                "symbol": asset.symbol,
                "market_type": market_type,
                "timeframe": timeframe,
            },
        )

        status_snap = MarketDataService(db).get_asset_status(asset_id)
        await ws_manager.send_json(
            connection_id,
            {
                "event": "status",
                "asset_id": asset_id,
                "market_type": market_type,
                "status": status_snap.data_status,
                "session_status": status_snap.session_status,
                "last_update_at": (
                    status_snap.last_update_at.isoformat()
                    if status_snap.last_update_at
                    else None
                ),
                "message": (
                    "Authorized OTC provider not configured."
                    if market_type == "OTC" and status_snap.data_status == "UNAVAILABLE"
                    else None
                ),
            },
        )
        return

    if action == "unsubscribe":
        raw_asset_id = payload.get("asset_id")
        market_type = str(payload.get("market_type") or "LIVE").upper()
        timeframe = str(payload.get("timeframe") or "1m")
        if raw_asset_id is not None:
            ch = f"md:{raw_asset_id}:{market_type}:{timeframe}"
            ws_manager.unsubscribe(connection_id, ch)
            await ws_manager.send_json(
                connection_id,
                {"event": "unsubscribed", "channel": ch},
            )
        else:
            removed = ws_manager.unsubscribe_prefix(connection_id, "md:")
            await ws_manager.send_json(
                connection_id,
                {"event": "unsubscribed", "channels": removed},
            )
        return

    await ws_manager.send_json(
        connection_id,
        {"event": "error", "code": "UNSUPPORTED_ACTION", "message": f"Unsupported action: {action}"},
    )


@ws_router.websocket("/ws/v1/market-data")
async def market_data_v1_ws(
    websocket: WebSocket,
    db: Session = Depends(get_db),
) -> None:
    """PRD 06 real-time market data stream supporting subscribe/unsubscribe/timeframe/market_type."""
    user_id = websocket.query_params.get("client_id", "anonymous")
    token = websocket.query_params.get("token")
    if token:
        from app.core.security import decode_access_token

        try:
            payload = decode_access_token(token)
            user_id = str(payload["sub"])
        except Exception:  # noqa: BLE001
            await websocket.close(code=1008, reason="Invalid authentication token")
            return

    connection_id = str(uuid4())
    accepted = await ws_manager.connect(
        websocket,
        connection_id=connection_id,
        user_id=user_id,
        channel="md:lobby",
    )
    if not accepted:
        return

    try:
        while True:
            raw_message = await websocket.receive_text()
            await _handle_v1_market_data_action(connection_id, raw_message, db)
    except WebSocketDisconnect:
        ws_manager.disconnect(connection_id)
    except Exception as exc:  # noqa: BLE001
        logger.error("WebSocket error on /ws/v1/market-data: %s", exc)
        ws_manager.disconnect(connection_id)
