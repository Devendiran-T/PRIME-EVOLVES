"""Authentication, session management, verification, and recovery endpoints."""

from fastapi import APIRouter, Cookie, Depends, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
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
from app.schemas.user import UserOut
from app.services.authentication.auth_service import AuthService
from app.services.users.user_service import to_user_out

router = APIRouter(prefix="/auth", tags=["Authentication"])

REFRESH_COOKIE_NAME = "veltrix_refresh_token"


def get_auth_service(db: Session = Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db), AuthRepository(db), AuditRepository(db))


def _set_refresh_cookie(response: Response, raw_token: str, max_age: int) -> None:
    settings = get_settings()
    response.set_cookie(
        key=REFRESH_COOKIE_NAME,
        value=raw_token,
        max_age=max_age,
        httponly=True,
        secure=(settings.app_env == "production"),
        samesite="lax",
        path="/api/v1/auth",
    )


def _clear_refresh_cookie(response: Response) -> None:
    response.delete_cookie(key=REFRESH_COOKIE_NAME, path="/api/v1/auth")


def _client_ip(request: Request) -> str | None:
    return request.client.host if request.client else None


@router.post(
    "/register",
    response_model=RegisterResponse,
    status_code=status.HTTP_201_CREATED,
)
def register(
    payload: RegisterRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> RegisterResponse:
    """Register a new user account in PENDING_VERIFICATION state."""
    return service.register(
        payload,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Authenticate user, issue short-lived access token, and set HttpOnly refresh cookie."""
    token_resp, raw_refresh, max_age = service.login(
        payload,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, raw_refresh, max_age)
    return token_resp


@router.post("/token", response_model=TokenResponse)
def oauth2_token(
    request: Request,
    response: Response,
    form_data: OAuth2PasswordRequestForm = Depends(),
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """OAuth2 password-flow token endpoint for Swagger UI Authorize."""
    token_resp, raw_refresh, max_age = service.login(
        LoginRequest(email=form_data.username, password=form_data.password),
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, raw_refresh, max_age)
    return token_resp


@router.post("/refresh", response_model=TokenResponse)
def refresh_token(
    request: Request,
    response: Response,
    refresh_cookie: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    service: AuthService = Depends(get_auth_service),
) -> TokenResponse:
    """Rotate refresh token from HttpOnly cookie and return a new access token."""
    token_resp, new_raw_refresh, max_age = service.refresh(
        refresh_cookie,
        ip_address=_client_ip(request),
        user_agent=request.headers.get("user-agent"),
    )
    _set_refresh_cookie(response, new_raw_refresh, max_age)
    return token_resp


@router.post("/logout", response_model=MessageResponse)
def logout(
    request: Request,
    response: Response,
    refresh_cookie: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Revoke current refresh token and clear session cookie."""
    service.logout(refresh_cookie, ip_address=_client_ip(request))
    _clear_refresh_cookie(response)
    return MessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserOut)
def auth_me(current_user: User = Depends(get_current_user)) -> UserOut:
    """Return authenticated user identity and roles."""
    return to_user_out(current_user)


@router.post("/forgot-password", response_model=MessageResponse)
def forgot_password(
    payload: ForgotPasswordRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Issue single-use password reset token without disclosing account existence."""
    return service.forgot_password(payload, ip_address=_client_ip(request))


@router.post("/reset-password", response_model=MessageResponse)
def reset_password(
    payload: ResetPasswordRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Reset password using a valid single-use reset token and revoke active sessions."""
    return service.reset_password(payload, ip_address=_client_ip(request))


@router.post("/verify-email", response_model=MessageResponse)
def verify_email(
    payload: VerifyEmailRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Verify user email address using a single-use verification token."""
    return service.verify_email(payload, ip_address=_client_ip(request))


@router.post("/resend-verification", response_model=MessageResponse)
def resend_verification(
    payload: ResendVerificationRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Re-issue email verification OTP & token without disclosing account existence."""
    return service.resend_verification(payload, ip_address=_client_ip(request))


@router.post("/resend-otp", response_model=MessageResponse)
def resend_otp(
    payload: ResendVerificationRequest,
    request: Request,
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Alias for resending 6-digit email verification OTP."""
    return service.resend_verification(payload, ip_address=_client_ip(request))


@router.get("/google/status", response_model=GoogleOAuthStatusResponse)
def google_oauth_status(
    service: AuthService = Depends(get_auth_service),
) -> GoogleOAuthStatusResponse:
    """Report whether Google OAuth credentials are configured."""
    return service.get_google_oauth_status()


@router.get("/google/login", response_model=GoogleOAuthStartResponse)
def google_oauth_login(
    service: AuthService = Depends(get_auth_service),
) -> GoogleOAuthStartResponse:
    """Start Google OAuth flow only when credentials are configured."""
    return service.start_google_oauth()


@router.post("/change-password", response_model=MessageResponse)
def change_password(
    payload: ChangePasswordRequest,
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Change authenticated user's password and invalidate all active sessions."""
    result = service.change_password(
        current_user, payload, ip_address=_client_ip(request)
    )
    _clear_refresh_cookie(response)
    return result


@router.get("/sessions", response_model=list[SessionOut])
def list_sessions(
    refresh_cookie: str | None = Cookie(default=None, alias=REFRESH_COOKIE_NAME),
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> list[SessionOut]:
    """List active refresh-token sessions for the current user."""
    return service.list_sessions(current_user, refresh_cookie)


@router.delete("/sessions/{session_id}", response_model=MessageResponse)
def revoke_session(
    session_id: int,
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Revoke a specific session owned by the authenticated user."""
    return service.revoke_session(current_user, session_id)


@router.post("/logout-all", response_model=MessageResponse)
def logout_all(
    request: Request,
    response: Response,
    current_user: User = Depends(get_current_user),
    service: AuthService = Depends(get_auth_service),
) -> MessageResponse:
    """Revoke all active sessions for the authenticated user."""
    result = service.logout_all(current_user, ip_address=_client_ip(request))
    _clear_refresh_cookie(response)
    return result
