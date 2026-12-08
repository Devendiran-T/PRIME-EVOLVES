"""Authentication, session rotation, OTP verification, and password recovery service."""

from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
import hmac
import secrets
import time
from urllib.parse import urlencode

from app.core.config import get_settings
from app.core.exceptions import (
    AppException,
    ConflictException,
    ForbiddenException,
    NotFoundException,
    RateLimitException,
    UnauthorizedException,
    ValidationException,
)
from app.core.security import (
    create_access_token,
    generate_otp_code,
    generate_secure_token,
    hash_otp,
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
    GoogleOAuthStartResponse,
    GoogleOAuthStatusResponse,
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
from app.services.authentication.email_delivery import send_auth_email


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
                "Too many failed login attempts. Your login is temporarily locked; please try again later."
            )

    def record_failure(self, key: str) -> None:
        self._failures[key].append(time.monotonic())

    def reset(self, key: str) -> None:
        self._failures.pop(key, None)


class OtpRateLimiter:
    """In-memory cooldown and hourly generation limiter keyed by normalized email."""

    def __init__(self) -> None:
        self._history: dict[str, deque[float]] = defaultdict(deque)

    def check_and_record(self, email: str) -> None:
        settings = get_settings()
        now = time.monotonic()
        entries = self._history[email]
        while entries and now - entries[0] > 3600:
            entries.popleft()

        if entries:
            elapsed = now - entries[-1]
            if elapsed < settings.otp_resend_cooldown_seconds:
                remaining = max(1, int(settings.otp_resend_cooldown_seconds - elapsed))
                raise RateLimitException(
                    f"Please wait {remaining} seconds before requesting another verification code."
                )

        if len(entries) >= settings.otp_max_generations_per_hour:
            raise RateLimitException(
                "Maximum OTP requests reached for this hour. Please try again later."
            )

        entries.append(now)


login_attempt_tracker = LoginAttemptTracker()
otp_rate_limiter = OtpRateLimiter()


class AuthService:
    """Handles registration, login, token rotation, recovery, and OTP verification."""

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
            raise ValidationException(
                "Password does not meet policy requirements.", details=errors
            )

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

    def _create_verification_challenge(self, user: User) -> tuple[str, str]:
        settings = get_settings()
        self.auth_repo.invalidate_active_email_verifications(user.id)
        raw_verify_token = generate_secure_token(32)
        raw_otp = generate_otp_code(6)
        expires_at = datetime.now(timezone.utc) + timedelta(
            minutes=settings.otp_expire_minutes
        )
        self.auth_repo.create_email_verification_token(
            user_id=user.id,
            token_hash=hash_token(raw_verify_token),
            otp_hash=hash_otp(user.id, raw_otp),
            expires_at=expires_at,
        )
        return raw_verify_token, raw_otp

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

        formatted_phone: str | None = None
        if payload.phone:
            raw_phone = payload.phone.strip()
            if payload.country_code and not raw_phone.startswith("+"):
                formatted_phone = f"{payload.country_code.strip()} {raw_phone}"
            else:
                formatted_phone = raw_phone

        user = self.user_repo.create_user(
            email=email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name.strip(),
            phone=formatted_phone,
            country=payload.country.strip(),
            terms_accepted_at=datetime.now(timezone.utc),
            status="PENDING_VERIFICATION",
            email_verified=False,
            default_role="USER",
        )
        if payload.country_code and user.profile is not None:
            user.profile.country_code = payload.country_code.strip()[:8]

        raw_verify_token, raw_otp = self._create_verification_challenge(user)

        send_auth_email(
            to_email=user.email,
            subject="PRIME EVOLVES — Your Email Verification Code",
            body=(
                f"Welcome to PRIME EVOLVES.\n\n"
                f"Your 6-digit verification code is: {raw_otp}\n"
                f"This code expires in {settings.otp_expire_minutes} minutes.\n"
            ),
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
            message="Registration successful. Enter the 6-digit code sent to your email.",
            user_id=user.id,
            email=user.email,
            status=user.status,
            email_verified=user.email_verified,
            dev_verification_token=raw_verify_token if expose_dev_token else None,
            dev_verification_otp=raw_otp if expose_dev_token else None,
            otp_expires_in_seconds=settings.otp_expire_minutes * 60,
            resend_cooldown_seconds=settings.otp_resend_cooldown_seconds,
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
            raise ForbiddenException(
                f"Account is {user.status.lower()} and cannot sign in."
            )
        if user.status == "SUSPENDED":
            raise ForbiddenException("Account is suspended. Contact support.")
        if not user.email_verified or user.status == "PENDING_VERIFICATION":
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
            self.auth_repo.invalidate_active_password_resets(user.id)
            raw_token = generate_secure_token(32)
            expires_at = datetime.now(timezone.utc) + timedelta(
                minutes=settings.password_reset_expire_minutes
            )
            self.auth_repo.create_password_reset_token(
                user_id=user.id,
                token_hash=hash_token(raw_token),
                expires_at=expires_at,
            )
            send_auth_email(
                to_email=user.email,
                subject="PRIME EVOLVES — Password Recovery",
                body=(
                    f"Use this single-use token to reset your password:\n{raw_token}\n"
                    f"It expires in {settings.password_reset_expire_minutes} minutes.\n"
                ),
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
        if (
            record is None
            or record.used_at is not None
            or record.invalidated_at is not None
        ):
            raise ValidationException("Invalid or already used password reset token.")

        now = datetime.now(timezone.utc)
        if _as_utc(record.expires_at) <= now:
            raise ValidationException("Password reset token has expired.")

        user = self.user_repo.get_by_id(record.user_id)
        if user is None:
            raise NotFoundException("User not found.")

        user.password_hash = hash_password(payload.new_password)
        record.used_at = now
        self.auth_repo.invalidate_active_password_resets(user.id)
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
        settings = get_settings()
        now = datetime.now(timezone.utc)

        if payload.token:
            record = self.auth_repo.get_email_verification_by_hash(
                hash_token(payload.token)
            )
            if (
                record is None
                or record.used_at is not None
                or record.invalidated_at is not None
            ):
                raise ValidationException("Invalid or already used verification token.")
            if _as_utc(record.expires_at) <= now:
                raise ValidationException("Verification token has expired.")
            user = self.user_repo.get_by_id(record.user_id)
            if user is None:
                raise NotFoundException("User not found.")
        else:
            email = normalize_email(str(payload.email))
            user = self.user_repo.get_by_email(email)
            if user is None:
                raise ValidationException("Invalid or expired verification code.")

            record = self.auth_repo.get_latest_active_email_verification(user.id)
            if record is None or _as_utc(record.expires_at) <= now:
                raise ValidationException("Invalid or expired verification code.")

            if record.attempt_count >= settings.otp_max_attempts:
                record.invalidated_at = now
                self.user_repo.db.commit()
                raise ValidationException(
                    "Maximum verification attempts exceeded. Request a new code."
                )

            expected_hash = record.otp_hash or ""
            actual_hash = hash_otp(user.id, str(payload.otp))
            if not hmac.compare_digest(expected_hash, actual_hash):
                record.attempt_count += 1
                if record.attempt_count >= settings.otp_max_attempts:
                    record.invalidated_at = now
                self.audit_repo.log(
                    actor_user_id=user.id,
                    action="EMAIL_OTP_FAILED",
                    resource_type="auth",
                    ip_address=ip_address,
                    status="FAILURE",
                )
                self.user_repo.db.commit()
                raise ValidationException("Invalid or expired verification code.")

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
        otp_rate_limiter.check_and_record(email)

        user = self.user_repo.get_by_email(email)
        dev_token: str | None = None
        dev_otp: str | None = None

        if user is not None and not user.email_verified:
            recent_count = self.auth_repo.count_recent_email_verifications(
                user.id, datetime.now(timezone.utc) - timedelta(hours=1)
            )
            if recent_count >= settings.otp_max_generations_per_hour:
                raise RateLimitException(
                    "Maximum OTP requests reached for this hour. Please try again later."
                )

            raw_token, raw_otp = self._create_verification_challenge(user)
            send_auth_email(
                to_email=user.email,
                subject="PRIME EVOLVES — New Verification Code",
                body=(
                    f"Your new 6-digit verification code is: {raw_otp}\n"
                    f"This code expires in {settings.otp_expire_minutes} minutes.\n"
                ),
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
                dev_otp = raw_otp

        return MessageResponse(
            message="If the account requires verification, a new 6-digit code has been issued.",
            dev_token=dev_token,
            dev_otp=dev_otp,
            cooldown_seconds=settings.otp_resend_cooldown_seconds,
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

    def get_google_oauth_status(self) -> GoogleOAuthStatusResponse:
        settings = get_settings()
        if settings.google_oauth_enabled:
            return GoogleOAuthStatusResponse(
                enabled=True,
                message="Google OAuth is enabled.",
            )
        return GoogleOAuthStatusResponse(
            enabled=False,
            message="Google OAuth is disabled. Configure GOOGLE_OAUTH_CLIENT_ID, GOOGLE_OAUTH_CLIENT_SECRET, and GOOGLE_OAUTH_REDIRECT_URI to enable it.",
        )

    def start_google_oauth(self) -> GoogleOAuthStartResponse:
        settings = get_settings()
        if not settings.google_oauth_enabled:
            raise AppException(
                "Google OAuth is not configured on this server.",
                status_code=503,
                error_code="OAUTH_NOT_CONFIGURED",
            )
        state = secrets.token_urlsafe(32)
        params = urlencode(
            {
                "client_id": settings.google_oauth_client_id,
                "redirect_uri": settings.google_oauth_redirect_uri,
                "response_type": "code",
                "scope": "openid email profile",
                "state": state,
                "access_type": "offline",
                "prompt": "consent",
            }
        )
        return GoogleOAuthStartResponse(
            authorization_url=f"https://accounts.google.com/o/oauth2/v2/auth?{params}",
            state=state,
        )
