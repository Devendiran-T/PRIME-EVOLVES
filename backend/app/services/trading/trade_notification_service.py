"""WebSocket trade lifecycle notification broadcaster."""

from typing import Any

from app.models.trading import Trade
from app.websockets.manager import ws_manager


class TradeNotificationService:
    """Broadcasts trade lifecycle events over /ws/trades/{account_id}."""

    @staticmethod
    async def publish_trade_event(
        trade: Trade,
        *,
        event_type: str,
        symbol: str,
    ) -> None:
        payload: dict[str, Any] = {
            "type": event_type,
            "trade_id": trade.public_trade_id,
            "id": trade.id,
            "account_id": trade.account_id,
            "status": trade.status,
            "result": trade.result,
            "direction": trade.direction,
            "symbol": symbol,
            "market_type": trade.market_type,
            "amount": str(trade.amount),
            "entry_price": str(trade.entry_price),
            "settlement_price": str(trade.settlement_price)
            if trade.settlement_price is not None
            else None,
            "profit_loss": str(trade.profit_loss)
            if trade.profit_loss is not None
            else None,
            "total_return": str(trade.total_return)
            if trade.total_return is not None
            else None,
            "expiry_timestamp": trade.expiry_timestamp.isoformat(),
        }
        await ws_manager.broadcast_channel(f"trades:{trade.account_id}", payload)
