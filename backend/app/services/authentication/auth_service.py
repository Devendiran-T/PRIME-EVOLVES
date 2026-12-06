"""Authentication, session rotation, verification, and password recovery service."""

import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import os

from app.core.config import get_settings
from app.core.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
    RateLimitException,
    UnauthorizedException,
    ValidationException,
)
from app.core.security import (
    create_access_token,
    generate_secure_token,
    hash_password,
    hash_token,
    normalize_email,
    validate_password_policy,
    verify_password,
)
from app.models.auth import RefreshToken
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.repositories.auth_repository import AuthRepository
from app.repositories.user_repository import UserRepository
from app.schemas.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    LoginRequest,
    MessageResponse,
    RegisterRequest,
    RegisterResponse,
    ResendVerificationRequest,
    ResetPasswordRequest,
    SessionOut,
    TokenResponse,
    VerifyEmailRequest,
)


def _as_utc(dt: datetime) -> datetime:
    """Normalize naive SQLite datetimes to UTC-aware for comparison."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class LoginAttemptTracker:
    """In-memory brute-force protection tracker keyed by normalized email + IP."""

    def __init__(self) -> None:
        self._failures: dict[str, deque[float]] = defaultdict(deque)

    def check_allowed(self, key: str) -> None:
        settings = get_settings()
        window_sec = settings.login_lockout_minutes * 60
        now = time.monotonic()
        attempts = self._failures[key]
        while attempts and now - attempts[0] > window_sec:
            attempts.popleft()
        if len(attempts) >= settings.login_max_attempts:
            raise RateLimitException(
                "Too many failed login attempts. Please try again later."
            )

    def record_failure(self, key: str) -> None:
        self._failures[key].append(time.monotonic())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)


login_attempt_tracker = LoginAttemptTracker()


class AuthService:
    """Handles registration, login, token rotation, recovery, and verification."""

    def __init__(
        self,
        user_repo: UserRepository,
        auth_repo: AuthRepository,
        audit_repo: AuditRepository,
    ) -> None:
        self.user_repo = user_repo
        self.auth_repo = auth_repo
        self.audit_repo = audit_repo

    def _assert_password_valid(self, password: str) -> None:
        errors = validate_password_policy(password)
        if errors:
            raise ValidationException("Password does not meet policy requirements.", details=errors)

    def _issue_session_tokens(
        self,
        user: User,
        *,
        remember_me: bool,
        ip_address: str | None,
        device_info: str | None,
    ) -> tuple[TokenResponse, str, int]:
        settings = get_settings()
        roles = [r.role_name for r in user.roles if r.status == "ACTIVE"]
        access_token = create_access_token(
            subject=str(user.id),
            extra_claims={"roles": roles, "status": user.status},
        )
        raw_refresh = generate_secure_token(48)
        ttl_days = (
            settings.refresh_token_remember_expire_days
            if remember_me
            else settings.refresh_token_expire_days
        )
        expires_at = datetime.now(timezone.utc) + timedelta(days=ttl_days)
        self.auth_repo.create_refresh_token(
            user_id=user.id,
            token_hash=hash_token(raw_refresh),
            expires_at=expires_at,
            device_info=device_info,
            ip_address=ip_address,
            remember_me=remember_me,
        )
        token_resp = TokenResponse(
            access_token=access_token,
            token_type="bearer",
            expires_in=settings.jwt_access_token_expire_minutes * 60,
        )
        return token_resp, raw_refresh, ttl_days * 86400

    def register(
        self,
        payload: RegisterRequest,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> RegisterResponse:
        settings = get_settings()
        email = normalize_email(payload.email)
        self._assert_password_valid(payload.password)

        if self.user_repo.get_by_email(email) is not None:
            raise ConflictException("An account with this email already exists.")

        auto_verify_dev = (
            settings.app_env == "development"
            and not settings.email_delivery_enabled
            and not os.environ.get("PYTEST_CURRENT_TEST")
        )
        user = self.user_repo.create_user(
            email=email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name.strip(),
            phone=payload.phone.strip() if payload.phone else None,
            country=payload.country.strip(),
            terms_accepted_at=datetime.now(timezone.utc),
            status="ACTIVE" if auto_verify_dev else "PENDING_VERIFICATION",
            email_verified=auto_verify_dev,
            default_role="USER",
        )

        raw_verify_token = generate_secure_token(32)
        expires_at = datetime.now(timezone.utc) + timedelta(
            hours=settings.email_verification_expire_hours
        )
        self.auth_repo.create_email_verification_token(
            user_id=user.id,
            token_hash=hash_token(raw_verify_token),
            expires_at=expires_at,
        )

        self.audit_repo.log(
            actor_user_id=user.id,
            action="USER_REGISTERED",
            resource_type="user",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.user_repo.db.commit()

        expose_dev_token = (
            not settings.email_delivery_enabled
            and settings.app_env in {"development", "test"}
        )
        return RegisterResponse(
            message="Registration successful. Please verify your email address.",
            user_id=user.id,
            email=user.email,
            status=user.status,
            email_verified=user.email_verified,
            dev_verification_token=raw_verify_token if expose_dev_token else None,
        )

    def login(
        self,
        payload: LoginRequest,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[TokenResponse, str, int]:
        email = normalize_email(payload.email)
        attempt_key = f"{email}:{ip_address or 'unknown'}"
        login_attempt_tracker.check_allowed(attempt_key)

        user = self.user_repo.get_by_email(email)
        if user is None or not verify_password(payload.password, user.password_hash):
            login_attempt_tracker.record_failure(attempt_key)
            self.audit_repo.log(
                actor_user_id=user.id if user else None,
                action="LOGIN_FAILED",
                resource_type="auth",
                ip_address=ip_address,
                user_agent=user_agent,
                status="FAILURE",
            )
            self.user_repo.db.commit()
            raise UnauthorizedException("Invalid email or password.")

        if user.status in {"BLOCKED", "DEACTIVATED"}:
            raise ForbiddenException(f"Account is {user.status.lower()} and cannot sign in.")
        if user.status == "SUSPENDED":
            raise ForbiddenException("Account is suspended. Contact support.")
        if not user.email_verified or user.status == "PENDING_VERIFICATION":
            settings = get_settings()
            if (
                settings.app_env == "development"
                and not settings.email_delivery_enabled
                and not os.environ.get("PYTEST_CURRENT_TEST")
            ):
                user.email_verified = True
                user.status = "ACTIVE"
            else:
                raise ForbiddenException("Email address is not verified.")

        login_attempt_tracker.reset(attempt_key)
        user.last_login_at = datetime.now(timezone.utc)

        token_resp, raw_refresh, max_age = self._issue_session_tokens(
            user,
            remember_me=payload.remember_me,
            ip_address=ip_address,
            device_info=user_agent[:255] if user_agent else None,
        )
        self.audit_repo.log(
            actor_user_id=user.id,
            action="USER_LOGIN",
            resource_type="auth",
            resource_id=str(user.id),
            ip_address=ip_address,
            user_agent=user_agent,
        )
        self.user_repo.db.commit()
        return token_resp, raw_refresh, max_age

    def refresh(
        self,
        raw_refresh_token: str | None,
        *,
        ip_address: str | None = None,
        user_agent: str | None = None,
    ) -> tuple[TokenResponse, str, int]:
        if not raw_refresh_token:
            raise UnauthorizedException("Refresh token missing.")

        record = self.auth_repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
        if record is None:
            raise UnauthorizedException("Invalid refresh token.")

        if record.revoked_at is not None:
            # Reuse detected: revoke all sessions for the user
            self.auth_repo.revoke_all_user_sessions(record.user_id)
            self.audit_repo.log(
                actor_user_id=record.user_id,
                action="REFRESH_TOKEN_REUSE_DETECTED",
                resource_type="auth",
                ip_address=ip_address,
                status="FAILURE",
            )
            self.user_repo.db.commit()
            raise UnauthorizedException("Session revoked due to token reuse.")

        now = datetime.now(timezone.utc)
        if _as_utc(record.expires_at) <= now:
            raise UnauthorizedException("Refresh token expired.")

        user = self.user_repo.get_by_id(record.user_id)
        if user is None or user.status in {"BLOCKED", "DEACTIVATED", "SUSPENDED"}:
            raise ForbiddenException("Account is not permitted to refresh session.")

        # Rotate token
        record.revoked_at = now
        token_resp, new_raw_refresh, max_age = self._issue_session_tokens(
            user,
            remember_me=record.remember_me,
            ip_address=ip_address,
            device_info=user_agent[:255] if user_agent else record.device_info,
        )
        self.user_repo.db.commit()
        return token_resp, new_raw_refresh, max_age

    def logout(
        self,
        raw_refresh_token: str | None,
        *,
        user_id: int | None = None,
        ip_address: str | None = None,
    ) -> None:
        if raw_refresh_token:
            record = self.auth_repo.get_refresh_token_by_hash(hash_token(raw_refresh_token))
            if record is not None and record.revoked_at is None:
                record.revoked_at = datetime.now(timezone.utc)
                user_id = user_id or record.user_id
        if user_id is not None:
            self.audit_repo.log(
                actor_user_id=user_id,
                action="USER_LOGOUT",
                resource_type="auth",
                ip_address=ip_address,
            )
        self.user_repo.db.commit()

    def logout_all(self, user: User, *, ip_address: str | None = None) -> MessageResponse:
        self.auth_repo.revoke_all_user_sessions(user.id)
        self.audit_repo.log(
            actor_user_id=user.id,
            action="USER_LOGOUT_ALL",
            resource_type="auth",
            ip_address=ip_address,
        )
        self.user_repo.db.commit()
        return MessageResponse(message="All active sessions have been revoked.")

    def forgot_password(
        self,
        payload: ForgotPasswordRequest,
        *,
        ip_address: str | None = None,
    ) -> MessageResponse:
        settings = get_settings()
        email = normalize_email(payload.email)
        user = self.user_repo.get_by_email(email)
        dev_token: str | None = None

        if user is not None and user.status not in {"BLOCKED", "DEACTIVATED"}:
            raw_token = generate_secure_token(32)
            expires_at = datetime.now(timezone.utc) + timedelta(
                minutes=settings.password_reset_expire_minutes
            )
            self.auth_repo.create_password_reset_token(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=expires_at,
            )
            self.audit_repo.log(
                actor_user_id=user.id,
                action="PASSWORD_RESET_REQUESTED",
                resource_type="auth",
                ip_address=ip_address,
            )
            self.user_repo.db.commit()
            if (
                not settings.email_delivery_enabled
                and settings.app_env in {"development", "test"}
            ):
                dev_token = raw_token

        return MessageResponse(
            message="If an account with that email exists, password reset instructions have been issued.",
            dev_token=dev_token,
        )

    def reset_password(
        self,
        payload: ResetPasswordRequest,
        *,
        ip_address: str | None = None,
    ) -> MessageResponse:
        self._assert_password_valid(payload.new_password)
        record = self.auth_repo.get_password_reset_by_hash(hash_token(payload.token))
        if record is None or record.used_at is not None:
            raise ValidationException("Invalid or already used password reset token.")

        now = datetime.now(timezone.utc)
        if _as_utc(record.expires_at) <= now:
            raise ValidationException("Password reset token has expired.")

        user = self.user_repo.get_by_id(record.user_id)
        if user is None:
            raise NotFoundException("User not found.")

        user.password_hash = hash_password(payload.new_password)
        record.used_at = now
        self.auth_repo.revoke_all_user_sessions(user.id)

        self.audit_repo.log(
            actor_user_id=user.id,
            action="PASSWORD_RESET_COMPLETED",
            resource_type="auth",
            ip_address=ip_address,
        )
        self.user_repo.db.commit()
        return MessageResponse(message="Password has been reset successfully.")

    def verify_email(
        self,
        payload: VerifyEmailRequest,
        *,
        ip_address: str | None = None,
    ) -> MessageResponse:
        record = self.auth_repo.get_email_verification_by_hash(hash_token(payload.token))
        if record is None or record.used_at is not None:
            raise ValidationException("Invalid or already used verification token.")

        now = datetime.now(timezone.utc)
        if _as_utc(record.expires_at) <= now:
            raise ValidationException("Verification token has expired.")

        user = self.user_repo.get_by_id(record.user_id)
        if user is None:
            raise NotFoundException("User not found.")

        user.email_verified = True
        if user.status == "PENDING_VERIFICATION":
            user.status = "ACTIVE"
        record.used_at = now

        self.audit_repo.log(
            actor_user_id=user.id,
            action="EMAIL_VERIFIED",
            resource_type="auth",
            ip_address=ip_address,
        )
        self.user_repo.db.commit()
        return MessageResponse(message="Email verified successfully.")

    def resend_verification(
        self,
        payload: ResendVerificationRequest,
        *,
        ip_address: str | None = None,
    ) -> MessageResponse:
        settings = get_settings()
        email = normalize_email(payload.email)
        user = self.user_repo.get_by_email(email)
        dev_token: str | None = None

        if user is not None and not user.email_verified:
            raw_token = generate_secure_token(32)
            expires_at = datetime.now(timezone.utc) + timedelta(
                hours=settings.email_verification_expire_hours
            )
            self.auth_repo.create_email_verification_token(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=expires_at,
            )
            self.audit_repo.log(
                actor_user_id=user.id,
                action="VERIFICATION_RESENT",
                resource_type="auth",
                ip_address=ip_address,
            )
            self.user_repo.db.commit()
            if (
                not settings.email_delivery_enabled
                and settings.app_env in {"development", "test"}
            ):
                dev_token = raw_token

        return MessageResponse(
            message="If the account requires verification, a new verification token has been issued.",
            dev_token=dev_token,
        )

    def change_password(
        self,
        user: User,
        payload: ChangePasswordRequest,
        *,
        ip_address: str | None = None,
    ) -> MessageResponse:
        if not verify_password(payload.current_password, user.password_hash):
            raise UnauthorizedException("Current password is incorrect.")
        self._assert_password_valid(payload.new_password)

        user.password_hash = hash_password(payload.new_password)
        self.auth_repo.revoke_all_user_sessions(user.id)
        self.audit_repo.log(
            actor_user_id=user.id,
            action="PASSWORD_CHANGED",
            resource_type="auth",
            ip_address=ip_address,
        )
        self.user_repo.db.commit()
        return MessageResponse(message="Password updated and active sessions revoked.")

    def list_sessions(
        self, user: User, current_refresh_token: str | None
    ) -> list[SessionOut]:
        current_hash = hash_token(current_refresh_token) if current_refresh_token else None
        sessions: list[RefreshToken] = self.auth_repo.list_active_sessions(user.id)
        return [
            SessionOut(
                id=s.id,
                device_info=s.device_info,
                ip_address=s.ip_address,
                remember_me=s.remember_me,
                expires_at=s.expires_at,
                created_at=s.created_at,
                is_current=(current_hash is not None and s.token_hash == current_hash),
            )
            for s in sessions
        ]

    def revoke_session(self, user: User, session_id: int) -> MessageResponse:
        record = self.auth_repo.get_refresh_token_by_id(session_id, user.id)
        if record is None:
            raise NotFoundException("Session not found.")
        if record.revoked_at is None:
            record.revoked_at = datetime.now(timezone.utc)
            self.audit_repo.log(
                actor_user_id=user.id,
                action="SESSION_REVOKED",
                resource_type="auth",
                resource_id=str(session_id),
            )
            self.user_repo.db.commit()
        return MessageResponse(message="Session revoked.")
