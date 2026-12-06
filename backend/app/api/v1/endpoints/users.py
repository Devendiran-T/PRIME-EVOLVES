"""Authenticated user profile and settings endpoints."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.user_repository import UserRepository
from app.schemas.user import (
    UserOut,
    UserProfileOut,
    UserProfileUpdateRequest,
    UserSettingsOut,
    UserSettingsUpdateRequest,
    UserUpdateRequest,
)
from app.services.users.user_service import UserService

router = APIRouter(prefix="/users", tags=["Users"])


def get_user_service(db: Session = Depends(get_db)) -> UserService:
    return UserService(UserRepository(db), AuditRepository(db))


@router.get("/me", response_model=UserOut)
def get_me(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserOut:
    """Retrieve current authenticated user details."""
    return service.get_me(current_user)


@router.patch("/me", response_model=UserOut)
def update_me(
    payload: UserUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserOut:
    """Update permitted self-service user fields."""
    return service.update_me(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.get("/me/profile", response_model=UserProfileOut)
def get_my_profile(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserProfileOut:
    """Retrieve extended profile for current user."""
    return service.get_profile(current_user)


@router.patch("/me/profile", response_model=UserProfileOut)
def update_my_profile(
    payload: UserProfileUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserProfileOut:
    """Update extended profile for current user."""
    return service.update_profile(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )


@router.get("/me/settings", response_model=UserSettingsOut)
def get_my_settings(
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserSettingsOut:
    """Retrieve persisted user preferences and notification settings."""
    return service.get_settings(current_user)


@router.patch("/me/settings", response_model=UserSettingsOut)
def update_my_settings(
    payload: UserSettingsUpdateRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    service: UserService = Depends(get_user_service),
) -> UserSettingsOut:
    """Update persisted user preferences and notification settings."""
    return service.update_settings(
        current_user,
        payload,
        ip_address=request.client.host if request.client else None,
    )
