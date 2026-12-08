"""User profile and preference settings service."""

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


def to_user_out(user: User) -> UserOut:
    roles = [r.role_name for r in user.roles if r.status == "ACTIVE"]
    return UserOut(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        country=user.country,
        status=user.status,
        email_verified=user.email_verified,
        phone_verified=bool(getattr(user, "phone_verified", False)),
        kyc_status=getattr(user, "kyc_status", "NOT_STARTED"),
        roles=roles,
        last_login_at=user.last_login_at,
        created_at=user.created_at,
    )


class UserService:
    """Handles self-service user profile and preference management."""

    def __init__(
        self, user_repo: UserRepository, audit_repo: AuditRepository
    ) -> None:
        self.user_repo = user_repo
        self.audit_repo = audit_repo

    def get_me(self, user: User) -> UserOut:
        return to_user_out(user)

    def update_me(
        self,
        user: User,
        payload: UserUpdateRequest,
        *,
        ip_address: str | None = None,
    ) -> UserOut:
        updated_fields: list[str] = []
        if payload.full_name is not None:
            user.full_name = payload.full_name.strip()
            updated_fields.append("full_name")
        if payload.phone is not None:
            cleaned_phone = payload.phone.strip() or None
            if cleaned_phone != user.phone:
                user.phone = cleaned_phone
                user.phone_verified = False
                updated_fields.append("phone")
        if payload.country is not None:
            user.country = payload.country.strip()
            updated_fields.append("country")

        if updated_fields:
            self.audit_repo.log(
                actor_user_id=user.id,
                action="USER_UPDATED",
                resource_type="user",
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"fields": updated_fields},
            )
            self.user_repo.db.commit()
        return to_user_out(user)

    def get_profile(self, user: User) -> UserProfileOut:
        profile = self.user_repo.get_or_create_profile(user)
        self.user_repo.db.commit()
        return UserProfileOut.model_validate(profile)

    def update_profile(
        self,
        user: User,
        payload: UserProfileUpdateRequest,
        *,
        ip_address: str | None = None,
    ) -> UserProfileOut:
        profile = self.user_repo.get_or_create_profile(user)
        data = payload.model_dump(exclude_unset=True)
        for field, value in data.items():
            setattr(profile, field, value)

        if data:
            self.audit_repo.log(
                actor_user_id=user.id,
                action="USER_PROFILE_UPDATED",
                resource_type="user_profile",
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"fields": list(data.keys())},
            )
            self.user_repo.db.commit()
        return UserProfileOut.model_validate(profile)

    def get_settings(self, user: User) -> UserSettingsOut:
        prefs = self.user_repo.get_or_create_preferences(user)
        self.user_repo.db.commit()
        return UserSettingsOut.model_validate(prefs)

    def update_settings(
        self,
        user: User,
        payload: UserSettingsUpdateRequest,
        *,
        ip_address: str | None = None,
    ) -> UserSettingsOut:
        prefs = self.user_repo.get_or_create_preferences(user)
        data = payload.model_dump(exclude_unset=True)
        for field, value in data.items():
            if field == "notification_preferences" and value is not None:
                prefs.notification_preferences = dict(value)
            elif value is not None:
                setattr(prefs, field, value)

        if data:
            self.audit_repo.log(
                actor_user_id=user.id,
                action="USER_SETTINGS_UPDATED",
                resource_type="user_preferences",
                resource_id=str(user.id),
                ip_address=ip_address,
                details={"fields": list(data.keys())},
            )
            self.user_repo.db.commit()
        return UserSettingsOut.model_validate(prefs)
