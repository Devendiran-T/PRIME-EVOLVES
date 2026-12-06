"""WebSocket endpoints for market data, account updates, and trade events."""

from uuid import uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from app.core.logging import get_logger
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
