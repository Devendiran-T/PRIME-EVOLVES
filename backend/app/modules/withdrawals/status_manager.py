"""Withdrawal finite-state machine, audit history, and notification triggers."""

import secrets
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.models.kyc import UserNotification
from app.modules.withdrawals.models import Withdrawal, WithdrawalStatusHistory

ALLOWED_WITHDRAWAL_TRANSITIONS: dict[str, set[str]] = {
    "REQUESTED": {
        "PENDING_VERIFICATION",
        "UNDER_REVIEW",
        "APPROVED",
        "PROCESSING",
        "REJECTED",
        "CANCELLED",
        "ON_HOLD",
        "EXPIRED",
    },
    "PENDING_VERIFICATION": {
        "UNDER_REVIEW",
        "APPROVED",
        "REJECTED",
        "CANCELLED",
        "ON_HOLD",
        "EXPIRED",
    },
    "UNDER_REVIEW": {
        "APPROVED",
        "PROCESSING",
        "REJECTED",
        "CANCELLED",
        "ON_HOLD",
        "EXPIRED",
    },
    "ON_HOLD": {"UNDER_REVIEW", "APPROVED", "REJECTED", "CANCELLED"},
    "APPROVED": {"PROCESSING", "COMPLETED", "FAILED", "REJECTED", "CANCELLED"},
    "PROCESSING": {"COMPLETED", "FAILED", "REJECTED"},
    "COMPLETED": set(),
    "REJECTED": set(),
    "FAILED": set(),
    "CANCELLED": set(),
    "EXPIRED": set(),
}

TERMINAL_WITHDRAWAL_STATUSES = {
    "COMPLETED",
    "REJECTED",
    "FAILED",
    "CANCELLED",
    "EXPIRED",
}


def notify_user(
    *,
    db: Session,
    user_id: int,
    title: str,
    message: str,
    tone: str = "gold",
    event_key: str | None = None,
) -> None:
    """Persist an in-app UserNotification reusing the existing notification table."""
    key = event_key or f"wdr_{user_id}_{secrets.token_hex(8)}"
    db.add(
        UserNotification(
            user_id=user_id,
            event_key=key,
            category="WITHDRAWAL",
            title=title,
            message=message,
            tone=tone,
            is_read=False,
        )
    )


def transition_withdrawal_status(
    *,
    db: Session,
    withdrawal: Withdrawal,
    new_status: str,
    changed_by: str,
    reason: str | None = None,
) -> bool:
    """Validate and record withdrawal status transition with immutable history."""
    prev = withdrawal.status
    if prev == new_status:
        return False

    allowed = ALLOWED_WITHDRAWAL_TRANSITIONS.get(prev, set())
    if new_status not in allowed:
        raise ValueError(
            f"Illegal withdrawal transition from {prev} to {new_status}"
        )

    withdrawal.status = new_status
    now = datetime.now(timezone.utc)
    if new_status == "APPROVED":
        withdrawal.approved_at = now
    elif new_status == "COMPLETED":
        withdrawal.completed_at = now

    db.add(
        WithdrawalStatusHistory(
            withdrawal_id=withdrawal.id,
            previous_status=prev,
            new_status=new_status,
            reason=reason,
            changed_by=changed_by,
            created_at=now,
        )
    )
    db.flush()
    return True
