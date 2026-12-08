"""PRD 16 Notification Center, Preferences, and Real-time Event Services."""

import secrets
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session

from app.models.kyc import UserNotification
from app.modules.notifications.models import NotificationPreference

DEFAULT_IN_APP_CATEGORIES = [
    "TRADING",
    "DEPOSIT",
    "WITHDRAWAL",
    "WALLET",
    "PROMOTION",
    "ACCOUNT",
    "SECURITY",
    "SYSTEM",
    "SUPPORT",
]

DEFAULT_EMAIL_CATEGORIES = [
    "SECURITY",
    "TRANSACTION",
    "TRADING",
    "SUPPORT",
    "MARKETING",
]

ESSENTIAL_PROTECTED = {("EMAIL", "SECURITY"), ("IN_APP", "SECURITY")}


def list_user_notifications(
    db: Session,
    *,
    user_id: int,
    category: str | None = None,
    search: str | None = None,
    unread_only: bool = False,
) -> list[UserNotification]:
    """List persisted notifications with category, search, and unread filters."""
    stmt = select(UserNotification).where(UserNotification.user_id == user_id)
    if category:
        stmt = stmt.where(UserNotification.category == category.strip().upper())
    if unread_only:
        stmt = stmt.where(UserNotification.is_read.is_(False))
    if search and search.strip():
        pat = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                UserNotification.title.ilike(pat),
                UserNotification.message.ilike(pat),
            )
        )
    return list(
        db.scalars(
            stmt.order_by(desc(UserNotification.created_at), desc(UserNotification.id)).limit(100)
        ).all()
    )


def get_unread_count(db: Session, user_id: int) -> int:
    """Return accurate unread notification count."""
    return int(
        db.scalar(
            select(func.count(UserNotification.id)).where(
                UserNotification.user_id == user_id,
                UserNotification.is_read.is_(False),
            )
        )
        or 0
    )


def set_notification_read_state(
    db: Session, *, user_id: int, notification_id: int, is_read: bool
) -> UserNotification:
    """Mark an owned notification read or unread."""
    row = db.scalar(
        select(UserNotification).where(
            UserNotification.id == notification_id,
            UserNotification.user_id == user_id,
        )
    )
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Notification not found."
        )
    row.is_read = is_read
    db.commit()
    db.refresh(row)
    return row


def ensure_default_preferences(db: Session, user_id: int) -> list[NotificationPreference]:
    """Seed default in-app and email preferences for a user idempotently."""
    existing = {
        (p.channel, p.category): p
        for p in db.scalars(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id
            )
        ).all()
    }
    added = False
    for cat in DEFAULT_IN_APP_CATEGORIES:
        if ("IN_APP", cat) not in existing:
            db.add(
                NotificationPreference(
                    user_id=user_id, channel="IN_APP", category=cat, is_enabled=True
                )
            )
            added = True
    for cat in DEFAULT_EMAIL_CATEGORIES:
        if ("EMAIL", cat) not in existing:
            db.add(
                NotificationPreference(
                    user_id=user_id,
                    channel="EMAIL",
                    category=cat,
                    is_enabled=(cat != "MARKETING"),
                )
            )
            added = True
    if added:
        db.commit()

    return list(
        db.scalars(
            select(NotificationPreference)
            .where(NotificationPreference.user_id == user_id)
            .order_by(NotificationPreference.channel.asc(), NotificationPreference.category.asc())
        ).all()
    )


def update_preferences(
    db: Session,
    *,
    user_id: int,
    updates: list[tuple[str, str, bool]],
) -> list[NotificationPreference]:
    """Persist user preference updates while protecting essential security alerts."""
    ensure_default_preferences(db, user_id)
    prefs = {
        (p.channel, p.category): p
        for p in db.scalars(
            select(NotificationPreference).where(
                NotificationPreference.user_id == user_id
            )
        ).all()
    }
    for channel, category, enabled in updates:
        key = (channel.strip().upper(), category.strip().upper())
        if key in ESSENTIAL_PROTECTED and not enabled:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Essential security notifications cannot be disabled.",
            )
        pref = prefs.get(key)
        if pref:
            pref.is_enabled = enabled
    db.commit()
    return ensure_default_preferences(db, user_id)


def create_idempotent_notification(
    db: Session,
    *,
    user_id: int,
    category: str,
    title: str,
    message: str,
    tone: str = "gold",
    event_key: str | None = None,
) -> UserNotification:
    """Create a notification idempotently by event_key."""
    key = event_key or f"evt_{user_id}_{secrets.token_hex(8)}"
    existing = db.scalar(
        select(UserNotification).where(
            UserNotification.user_id == user_id, UserNotification.event_key == key
        )
    )
    if existing:
        return existing
    row = UserNotification(
        user_id=user_id,
        event_key=key,
        category=category.strip().upper(),
        title=title,
        message=message,
        tone=tone,
        is_read=False,
    )
    db.add(row)
    db.flush()
    return row
