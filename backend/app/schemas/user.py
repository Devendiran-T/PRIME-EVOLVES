"""User identity, profile, and settings schemas."""

from datetime import date, datetime
from typing import Any

from pydantic import BaseModel, ConfigDict, Field, field_validator


class UserOut(BaseModel):
    """Authenticated user summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    email: str
    full_name: str
    phone: str | None = None
    country: str | None = None
    status: str
    email_verified: bool
    phone_verified: bool = False
    kyc_status: str = "NOT_STARTED"
    roles: list[str] = []
    last_login_at: datetime | None = None
    created_at: datetime


class UserUpdateRequest(BaseModel):
    """Permitted self-service user fields (never allows role or status changes)."""

    full_name: str | None = Field(default=None, min_length=2, max_length=150)
    phone: str | None = Field(default=None, max_length=32)
    country: str | None = Field(default=None, min_length=2, max_length=64)


class UserProfileOut(BaseModel):
    """User profile details."""

    model_config = ConfigDict(from_attributes=True)

    user_id: int
    first_name: str | None = None
    last_name: str | None = None
    display_name: str | None = None
    date_of_birth: date | None = None
    country_code: str | None = None
    nationality: str | None = None
    state: str | None = None
    city: str | None = None
    postal_code: str | None = None
    residential_address: str | None = None
    preferred_language: str
    timezone: str
    avatar_url: str | None = None
    profile_photo_reference: str | None = None


class UserProfileUpdateRequest(BaseModel):
    """Permitted profile fields."""

    first_name: str | None = Field(default=None, max_length=100)
    last_name: str | None = Field(default=None, max_length=100)
    display_name: str | None = Field(default=None, max_length=120)
    date_of_birth: date | None = None
    country_code: str | None = Field(default=None, max_length=8)
    nationality: str | None = Field(default=None, max_length=64)
    state: str | None = Field(default=None, max_length=100)
    city: str | None = Field(default=None, max_length=100)
    postal_code: str | None = Field(default=None, max_length=32)
    residential_address: str | None = Field(default=None, max_length=255)
    preferred_language: str | None = Field(default=None, max_length=16)
    timezone: str | None = Field(default=None, max_length=64)
    avatar_url: str | None = Field(default=None, max_length=512)

    @field_validator("date_of_birth")
    @classmethod
    def validate_dob_not_future(cls, value: date | None) -> date | None:
        if value is not None and value >= date.today():
            raise ValueError("Date of birth must be in the past.")
        return value


class NotificationPreferences(BaseModel):
    email_notifications: bool = True
    security_alerts: bool = True
    account_updates: bool = True


class UserSettingsOut(BaseModel):
    """Persisted user preferences and notification settings."""

    model_config = ConfigDict(from_attributes=True)

    language: str
    timezone: str
    display_currency: str
    theme: str
    notification_preferences: dict[str, Any]


class UserSettingsUpdateRequest(BaseModel):
    language: str | None = Field(default=None, max_length=16)
    timezone: str | None = Field(default=None, max_length=64)
    display_currency: str | None = Field(default=None, max_length=16)
    theme: str | None = Field(default=None, max_length=16)
    notification_preferences: NotificationPreferences | None = None
