"""Authentication and role-based access control dependencies."""

from collections.abc import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.exceptions import ForbiddenException, UnauthorizedException
from app.core.security import (
    TokenExpiredError,
    TokenInvalidError,
    decode_access_token,
)
from app.models.user import User
from app.repositories.user_repository import UserRepository

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Validate Bearer JWT and enforce user existence and status on every request."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedException("Authentication credentials were not provided.")

    try:
        payload = decode_access_token(credentials.credentials)
    except TokenExpiredError as exc:
        raise UnauthorizedException("Access token has expired.") from exc
    except TokenInvalidError as exc:
        raise UnauthorizedException("Invalid access token.") from exc

    subject = payload.get("sub")
    if not subject or payload.get("type") != "access":
        raise UnauthorizedException("Invalid access token payload.")

    try:
        user_id = int(subject)
    except ValueError as exc:
        raise UnauthorizedException("Invalid token subject.") from exc

    user = UserRepository(db).get_by_id(user_id)
    if user is None:
        raise UnauthorizedException("User no longer exists.")

    if user.status in {"BLOCKED", "DEACTIVATED"}:
        raise ForbiddenException(f"Account is {user.status.lower()}.")
    if user.status == "SUSPENDED":
        raise ForbiddenException("Account is suspended.")
    if not user.email_verified or user.status == "PENDING_VERIFICATION":
        raise ForbiddenException("Email verification is required.")

    return user


def get_optional_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User | None:
    """Return authenticated user when Authorization Bearer token is present, else None."""
    if credentials is None:
        return None
    return get_current_user(credentials=credentials, db=db)


def require_roles(*allowed_roles: str) -> Callable[[User], User]:
    """Dependency factory enforcing database-backed RBAC roles."""

    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        active_roles = {
            r.role_name for r in current_user.roles if r.status == "ACTIVE"
        }
        if not active_roles.intersection(allowed_roles):
            raise ForbiddenException("Insufficient permissions for this operation.")
        return current_user

    return role_checker
