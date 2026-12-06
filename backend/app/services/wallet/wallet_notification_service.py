"""WebSocket broadcaster for authenticated user wallet updates."""

from decimal import Decimal
from typing import Any

from app.websockets.manager import ws_manager


class WalletNotificationService:
    """Broadcasts wallet events over /ws/wallet/{user_id} and /ws/account/{account_id}."""

    @staticmethod
    async def publish_wallet_event(
        *,
        user_id: int,
        account_id: int,
        wallet_id: int,
        event_type: str,
        total_balance: Decimal,
        available_balance: Decimal,
        reserved_balance: Decimal,
        transaction_reference: str | None = None,
        amount: Decimal | None = None,
    ) -> None:
        payload: dict[str, Any] = {
            "type": event_type,
            "user_id": user_id,
            "account_id": account_id,
            "wallet_id": wallet_id,
            "total_balance": str(total_balance),
            "available_balance": str(available_balance),
            "reserved_balance": str(reserved_balance),
            "transaction_reference": transaction_reference,
            "amount": str(amount) if amount is not None else None,
        }
        await ws_manager.broadcast_channel(f"wallet:{user_id}", payload)
        await ws_manager.broadcast_channel(f"account:{account_id}", payload)
