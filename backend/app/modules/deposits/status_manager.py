"""Strict finite-state-machine transitions and audit history for deposits."""

from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.modules.deposits.models import Deposit, DepositStatusHistory

ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    "CREATED": {"PENDING_PAYMENT", "FAILED", "CANCELLED"},
    "PENDING_PAYMENT": {"CONFIRMED", "FAILED", "EXPIRED", "CANCELLED"},
    "CONFIRMED": {"CREDITED", "FAILED"},
    "CREDITED": set(),
    "FAILED": set(),
    "EXPIRED": set(),
    "CANCELLED": set(),
}

TERMINAL_STATUSES = {"CREDITED", "FAILED", "EXPIRED", "CANCELLED"}


def transition_deposit_status(
    *,
    db: Session,
    deposit: Deposit,
    new_status: str,
    source: str,
    notes: str | None = None,
) -> bool:
    """Apply a validated state transition and append immutable status history."""
    prev = deposit.status
    if prev == new_status:
        return False

    allowed = ALLOWED_TRANSITIONS.get(prev, set())
    if new_status not in allowed:
        raise ValueError(
            f"Illegal deposit status transition from {prev} to {new_status}"
        )

    deposit.status = new_status
    db.add(
        DepositStatusHistory(
            deposit_id=deposit.id,
            previous_status=prev,
            new_status=new_status,
            source=source,
            notes=notes,
            created_at=datetime.now(timezone.utc),
        )
    )
    return True
