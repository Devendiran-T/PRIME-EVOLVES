"""At-rest symmetric encryption for sensitive payout destination payloads."""

import base64
import hashlib
import json
from typing import Any

from cryptography.fernet import Fernet

from app.core.config import get_settings


def _get_fernet() -> Fernet:
    secret = get_settings().jwt_secret.encode("utf-8")
    digest = hashlib.sha256(secret).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def encrypt_destination_payload(payload: dict[str, Any]) -> str:
    """Encrypt payout destination dictionary as a Fernet token string."""
    raw = json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8")
    return _get_fernet().encrypt(raw).decode("utf-8")


def decrypt_destination_payload(token: str) -> dict[str, Any]:
    """Decrypt payout destination payload for authorized server-side verification."""
    raw = _get_fernet().decrypt(token.encode("utf-8"))
    return dict(json.loads(raw.decode("utf-8")))
