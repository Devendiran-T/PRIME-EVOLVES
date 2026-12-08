"""Authentication, session, verification, OTP, and password recovery schemas."""

from datetime import datetime
import re

from pydantic import BaseModel, ConfigDict, EmailStr, Field, model_validator


class RegisterRequest(BaseModel):
    """User registration payload."""

    full_name: str = Field(min_length=2, max_length=150)
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)
    country: str = Field(min_length=2, max_length=64)
    country_code: str | None = Field(default=None, max_length=8)
    phone: str | None = Field(default=None, max_length=32)
    terms_accepted: bool

    @model_validator(mode="after")
    def validate_registration(self) -> "RegisterRequest":
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        if not self.terms_accepted:
            raise ValueError("Terms and conditions must be accepted.")
        if self.phone:
            digits = re.sub(r"\D", "", self.phone)
            if len(digits) < 6 or len(digits) > 15:
                raise ValueError("Phone number must contain between 6 and 15 digits.")
        return self


class LoginRequest(BaseModel):
    """User login payload."""

    email: EmailStr
    password: str = Field(min_length=1, max_length=128)
    remember_me: bool = False


class TokenResponse(BaseModel):
    """Short-lived access token response (refresh token stays in HttpOnly cookie)."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int


class RegisterResponse(BaseModel):
    """Registration outcome without leaking sensitive credentials."""

    message: str
    user_id: int
    email: str
    status: str
    email_verified: bool
    dev_verification_token: str | None = None
    dev_verification_otp: str | None = None
    otp_expires_in_seconds: int = 600
    resend_cooldown_seconds: int = 60


class ForgotPasswordRequest(BaseModel):
    email: EmailStr


class ResetPasswordRequest(BaseModel):
    token: str = Field(min_length=16, max_length=256)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_match(self) -> "ResetPasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class VerifyEmailRequest(BaseModel):
    """Supports either single-use verification token link OR email + 6-digit OTP."""

    token: str | None = Field(default=None, min_length=16, max_length=256)
    email: EmailStr | None = None
    otp: str | None = Field(default=None, pattern=r"^\d{6}$")

    @model_validator(mode="after")
    def validate_target(self) -> "VerifyEmailRequest":
        if not self.token and not (self.email and self.otp):
            raise ValueError("Provide either a verification token or email with 6-digit OTP.")
        return self


class ResendVerificationRequest(BaseModel):
    email: EmailStr


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)
    confirm_password: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_match(self) -> "ChangePasswordRequest":
        if self.new_password != self.confirm_password:
            raise ValueError("Passwords do not match.")
        return self


class MessageResponse(BaseModel):
    message: str
    dev_token: str | None = None
    dev_otp: str | None = None
    cooldown_seconds: int | None = None


class GoogleOAuthStatusResponse(BaseModel):
    enabled: bool
    message: str


class GoogleOAuthStartResponse(BaseModel):
    authorization_url: str
    state: str


class SessionOut(BaseModel):
    """Active refresh-token session summary."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    device_info: str | None = None
    ip_address: str | None = None
    remember_me: bool
    expires_at: datetime
    created_at: datetime
    is_current: bool = False
