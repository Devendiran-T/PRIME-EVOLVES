"""Security utilities: password hashing, password policy, JWT & opaque tokens."""

import hashlib
import re
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import bcrypt

try:
    import jwt as _pyjwt
    from jwt import ExpiredSignatureError as TokenExpiredError
    from jwt import InvalidTokenError as TokenInvalidError

    def _jwt_encode(payload: dict[str, Any], secret: str, algorithm: str) -> str:
        return _pyjwt.encode(payload, secret, algorithm=algorithm)

    def _jwt_decode(token: str, secret: str, algorithms: list[str]) -> dict[str, Any]:
        return _pyjwt.decode(token, secret, algorithms=algorithms)
except ImportError:  # pragma: no cover
    from jose import JWTError as TokenInvalidError
    from jose import jwt as _jose_jwt
    from jose.exceptions import ExpiredSignatureError as TokenExpiredError

    def _jwt_encode(payload: dict[str, Any], secret: str, algorithm: str) -> str:
        return _jose_jwt.encode(payload, secret, algorithm=algorithm)

    def _jwt_decode(token: str, secret: str, algorithms: list[str]) -> dict[str, Any]:
        return _jose_jwt.decode(token, secret, algorithms=algorithms)

from app.core.config import get_settings

PASSWORD_MIN_LENGTH = 8
PASSWORD_UPPER_RE = re.compile(r"[A-Z]")
PASSWORD_LOWER_RE = re.compile(r"[a-z]")
PASSWORD_DIGIT_RE = re.compile(r"\d")
PASSWORD_SPECIAL_RE = re.compile(r"[^A-Za-z0-9]")


def normalize_email(email: str) -> str:
    """Normalize email address by trimming whitespace and lowercasing."""
    return email.strip().lower()


def validate_password_policy(password: str) -> list[str]:
    """Return list of password policy violation messages (empty if valid)."""
    min_len = max(PASSWORD_MIN_LENGTH, get_settings().password_min_length)
    errors: list[str] = []
    if len(password) < min_len:
        errors.append(f"Password must be at least {min_len} characters long.")
    if not PASSWORD_UPPER_RE.search(password):
        errors.append("Password must contain at least one uppercase letter.")
    if not PASSWORD_LOWER_RE.search(password):
        errors.append("Password must contain at least one lowercase letter.")
    if not PASSWORD_DIGIT_RE.search(password):
        errors.append("Password must contain at least one digit.")
    if not PASSWORD_SPECIAL_RE.search(password):
        errors.append("Password must contain at least one special character.")
    return errors


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    return bcrypt.checkpw(plain_password.encode("utf-8"), password_hash.encode("utf-8"))


def generate_secure_token(nbytes: int = 48) -> str:
    """Generate a cryptographically secure URL-safe opaque token."""
    return secrets.token_urlsafe(nbytes)


def generate_otp_code(length: int = 6) -> str:
    """Generate a cryptographically random numeric OTP code."""
    return "".join(str(secrets.randbelow(10)) for _ in range(length))


def hash_token(raw_token: str) -> str:
    """Hash an opaque token using SHA-256 for safe database storage."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def hash_otp(user_id: int, otp_code: str) -> str:
    """Hash a numeric OTP scoped to a user ID for safe database storage."""
    return hashlib.sha256(f"{user_id}:{otp_code}".encode("utf-8")).hexdigest()


def create_access_token(
    subject: str,
    extra_claims: dict[str, Any] | None = None,
    expires_delta: timedelta | None = None,
) -> str:
    """Create a signed JWT access token."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.jwt_access_token_expire_minutes)
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "iat": now,
        "exp": expire,
        "type": "access",
        "jti": secrets.token_hex(8),
    }
    if extra_claims:
        payload.update(extra_claims)
    return _jwt_encode(payload, settings.jwt_secret, settings.jwt_algorithm)


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    return _jwt_decode(
        token,
        settings.jwt_secret,
        [settings.jwt_algorithm],
    )
