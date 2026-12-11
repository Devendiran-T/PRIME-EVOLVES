"""Trade lifecycle state-transition enforcement and event logging."""

from typing import Any

from sqlalchemy.orm import Session

from app.core.exceptions import ValidationException
from app.models.trading import Trade, TradeEvent

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "PENDING": {"VALIDATING", "REJECTED", "CANCELLED"},
    "VALIDATING": {"PROVIDER_PENDING", "ACCEPTED", "REJECTED", "UNKNOWN", "RECONCILIATION_PENDING"},
    "PROVIDER_PENDING": {"ACCEPTED", "REJECTED", "UNKNOWN", "RECONCILIATION_PENDING"},
    "UNKNOWN": {"RECONCILIATION_PENDING", "ACCEPTED", "REJECTED", "CANCELLED"},
    "RECONCILIATION_PENDING": {"ACCEPTED", "REJECTED", "CANCELLED"},
    "ACCEPTED": {"OPEN", "CANCELLED"},
    "OPEN": {"EXPIRING", "SETTLING", "SETTLEMENT_REVIEW", "WON", "LOST", "DRAW", "REFUNDED"},
    "EXPIRING": {"SETTLING", "RESULT_PENDING", "SETTLEMENT_REVIEW"},
    "SETTLING": {
        "RESULT_PENDING",
        "RESULT_VERIFIED",
        "WON",
        "LOST",
        "DRAW",
        "REFUNDED",
        "SETTLEMENT_REVIEW",
        "RECONCILIATION_PENDING",
    },
    "RESULT_PENDING": {
        "SETTLING",
        "RESULT_VERIFIED",
        "WON",
        "LOST",
        "DRAW",
        "REFUNDED",
        "SETTLEMENT_REVIEW",
        "RECONCILIATION_PENDING",
    },
    "RESULT_VERIFIED": {"WON", "LOST", "DRAW", "REFUNDED"},
    "SETTLEMENT_REVIEW": {"WON", "LOST", "DRAW", "REFUNDED", "CANCELLED"},
    "WON": set(),
    "LOST": set(),
    "DRAW": set(),
    "REFUNDED": set(),
    "REJECTED": set(),
    "CANCELLED": set(),
}


class TradeStateService:
    """Enforces valid trade status transitions and records immutable trade events."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def transition(
        self,
        trade: Trade,
        new_status: str,
        *,
        event_type: str,
        payload: dict[str, Any] | None = None,
    ) -> None:
        prev = trade.status
        if prev != new_status and new_status not in ALLOWED_TRANSITIONS.get(prev, set()):
            raise ValidationException(
                f"Invalid trade state transition from {prev} to {new_status}."
            )
        trade.status = new_status
        self.db.add(
            TradeEvent(
                trade_id=trade.id,
                event_type=event_type,
                previous_status=prev,
                new_status=new_status,
                event_payload=payload,
            )
        )
        self.db.flush()
