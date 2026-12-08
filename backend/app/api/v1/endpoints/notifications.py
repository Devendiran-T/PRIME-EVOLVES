"""In-app notifications & preferences endpoints (PRD 04 + PRD 16)."""

from fastapi import APIRouter, Depends, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import NotFoundException
from app.models.user import User
from app.modules.notifications.service import (
    ensure_default_preferences,
    get_unread_count,
    list_user_notifications,
    set_notification_read_state,
    update_preferences,
)
from app.repositories.kyc_repository import KycRepository
from app.schemas.kyc import UserNotificationOut

router = APIRouter(prefix="/notifications", tags=["Notifications"])


class UnreadCountOut(BaseModel):
    unread_count: int


class PreferenceItemOut(BaseModel):
    channel: str
    category: str
    is_enabled: bool


class PreferenceUpdateItem(BaseModel):
    channel: str
    category: str
    is_enabled: bool


class UpdatePreferencesRequest(BaseModel):
    preferences: list[PreferenceUpdateItem]


@router.get("", response_model=list[UserNotificationOut])
def list_notifications(
    category: str | None = Query(default=None),
    search: str | None = Query(default=None),
    unread_only: bool = Query(default=False),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[UserNotificationOut]:
    """List persisted in-app notifications for the authenticated user."""
    rows = list_user_notifications(
        db,
        user_id=current_user.id,
        category=category,
        search=search,
        unread_only=unread_only,
    )
    return [UserNotificationOut.model_validate(r) for r in rows]


@router.get("/unread-count", response_model=UnreadCountOut)
def get_unread_count_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> UnreadCountOut:
    """Return unread notification badge count."""
    return UnreadCountOut(unread_count=get_unread_count(db, current_user.id))


@router.get("/preferences", response_model=list[PreferenceItemOut])
def get_preferences_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PreferenceItemOut]:
    """Retrieve user's notification channel preferences."""
    prefs = ensure_default_preferences(db, current_user.id)
    return [
        PreferenceItemOut(
            channel=p.channel, category=p.category, is_enabled=p.is_enabled
        )
        for p in prefs
    ]


@router.put("/preferences", response_model=list[PreferenceItemOut])
def put_preferences_route(
    payload: UpdatePreferencesRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PreferenceItemOut]:
    """Update notification preferences while protecting essential security alerts."""
    prefs = update_preferences(
        db,
        user_id=current_user.id,
        updates=[(p.channel, p.category, p.is_enabled) for p in payload.preferences],
    )
    return [
        PreferenceItemOut(
            channel=p.channel, category=p.category, is_enabled=p.is_enabled
        )
        for p in prefs
    ]


@router.post("/read-all")
@router.post("/mark-all-read")
def mark_all_notifications_read(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Mark all in-app notifications as read."""
    KycRepository(db).mark_all_notifications_read(current_user.id)
    db.commit()
    return {"message": "Notifications marked as read."}


@router.post("/{notification_id}/read")
@router.patch("/{notification_id}/read")
def mark_notification_read(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Mark a single owned notification as read."""
    set_notification_read_state(
        db, user_id=current_user.id, notification_id=notification_id, is_read=True
    )
    return {"message": "Notification marked as read."}


@router.patch("/{notification_id}/unread")
def mark_notification_unread(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Mark a single owned notification as unread."""
    set_notification_read_state(
        db, user_id=current_user.id, notification_id=notification_id, is_read=False
    )
    return {"message": "Notification marked as unread."}


@router.delete("/{notification_id}")
def delete_notification(
    notification_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, str]:
    """Delete a single owned notification."""
    ok = KycRepository(db).delete_notification(current_user.id, notification_id)
    if not ok:
        raise NotFoundException("Notification not found.")
    db.commit()
    return {"message": "Notification removed."}
