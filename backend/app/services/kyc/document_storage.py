"""Private encrypted file storage and signature validation for photos and KYC documents."""

import base64
from datetime import timedelta
import hashlib
from pathlib import Path
from uuid import uuid4

from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.exceptions import UnauthorizedException, ValidationException
from app.core.security import create_access_token, decode_access_token

BLOCKED_EXTENSIONS = {
    ".exe",
    ".dll",
    ".bat",
    ".cmd",
    ".sh",
    ".ps1",
    ".js",
    ".mjs",
    ".ts",
    ".py",
    ".php",
    ".pl",
    ".rb",
    ".jar",
    ".msi",
    ".com",
    ".scr",
    ".svg",
    ".html",
    ".htm",
}

EXECUTABLE_SIGNATURES = (
    b"MZ",
    b"\x7fELF",
    b"#!",
    b"<?php",
    b"<script",
    b"<svg",
)

PHOTO_ALLOWED_MIMES = {"image/jpeg", "image/jpg", "image/png"}
KYC_ALLOWED_MIMES = {"image/jpeg", "image/jpg", "image/png", "application/pdf"}


def _get_fernet() -> Fernet:
    settings = get_settings()
    if settings.kyc_encryption_key.strip():
        raw = settings.kyc_encryption_key.strip().encode("utf-8")
        try:
            return Fernet(raw)
        except Exception:
            pass
    digest = hashlib.sha256(settings.jwt_secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


def _detect_magic_mime(data: bytes) -> str | None:
    if len(data) < 8:
        return None
    stripped = data.lstrip()[:64].lower()
    for sig in EXECUTABLE_SIGNATURES:
        if data.startswith(sig) or stripped.startswith(sig.lower()):
            return "application/x-executable"
    if data.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if data.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if data.startswith(b"%PDF-"):
        return "application/pdf"
    return None


def validate_upload_bytes(
    *,
    data: bytes,
    filename: str,
    declared_mime: str | None,
    max_bytes: int,
    allow_pdf: bool,
) -> tuple[str, str]:
    """Validate file extension, size, MIME, and magic-byte signature."""
    safe_name = Path(filename or "upload").name
    ext = Path(safe_name).suffix.lower()
    if ext in BLOCKED_EXTENSIONS:
        raise ValidationException("Executable or script files are strictly prohibited.")

    if not data:
        raise ValidationException("Uploaded file is empty.")
    if len(data) > max_bytes:
        max_mb = max_bytes / (1024 * 1024)
        raise ValidationException(
            f"File exceeds maximum allowed size of {max_mb:.1f} MB."
        )

    detected_mime = _detect_magic_mime(data)
    if detected_mime == "application/x-executable" or detected_mime is None:
        raise ValidationException(
            "Unsupported or unsafe file signature. Only valid JPG, PNG, or PDF files are permitted."
            if allow_pdf
            else "Unsupported or unsafe image signature. Only valid JPG or PNG images are permitted."
        )

    allowed = KYC_ALLOWED_MIMES if allow_pdf else PHOTO_ALLOWED_MIMES
    if detected_mime not in allowed:
        raise ValidationException(
            "Unsupported file format. Only JPG and PNG are allowed."
            if not allow_pdf
            else "Unsupported document format. Allowed formats: JPG, JPEG, PNG, PDF."
        )

    if declared_mime:
        normalized_declared = declared_mime.split(";")[0].strip().lower()
        if normalized_declared == "image/jpg":
            normalized_declared = "image/jpeg"
        if normalized_declared not in allowed:
            raise ValidationException("Declared MIME type is not permitted.")
        if normalized_declared != detected_mime:
            raise ValidationException(
                "File content signature does not match the declared file type."
            )

    return safe_name[:255], detected_mime


def store_private_encrypted_file(*, bucket: str, data: bytes) -> str:
    """Encrypt bytes at rest and store outside public web directories."""
    settings = get_settings()
    base_dir = Path(settings.private_storage_dir).resolve()
    target_dir = (base_dir / bucket).resolve()
    if base_dir not in target_dir.parents:
        raise ValidationException("Invalid storage bucket.")
    target_dir.mkdir(parents=True, exist_ok=True)

    storage_ref = f"{uuid4().hex}.enc"
    encrypted = _get_fernet().encrypt(data)
    (target_dir / storage_ref).write_bytes(encrypted)
    return storage_ref


def read_private_encrypted_file(*, bucket: str, storage_ref: str) -> bytes:
    """Safely read and decrypt a privately stored file by reference."""
    if not storage_ref or Path(storage_ref).name != storage_ref:
        raise ValidationException("Invalid file reference.")
    settings = get_settings()
    base_dir = Path(settings.private_storage_dir).resolve()
    target_path = (base_dir / bucket / storage_ref).resolve()
    if base_dir not in target_path.parents or not target_path.exists():
        raise ValidationException("Stored file could not be located.")
    try:
        return _get_fernet().decrypt(target_path.read_bytes())
    except InvalidToken as exc:
        raise ValidationException("Stored file integrity check failed.") from exc


def delete_private_file(*, bucket: str, storage_ref: str | None) -> None:
    """Remove a privately stored encrypted file if present."""
    if not storage_ref or Path(storage_ref).name != storage_ref:
        return
    settings = get_settings()
    target_path = (Path(settings.private_storage_dir).resolve() / bucket / storage_ref).resolve()
    if target_path.exists() and target_path.is_file():
        target_path.unlink(missing_ok=True)


def create_signed_file_token(*, user_id: int, resource_id: int | str, scope: str) -> str:
    """Generate a short-lived signed download token (5-minute TTL)."""
    return create_access_token(
        subject=str(user_id),
        extra_claims={"scope": scope, "resource_id": str(resource_id)},
        expires_delta=timedelta(minutes=5),
    )


def verify_signed_file_token(*, token: str, expected_scope: str, expected_resource_id: int | str) -> int:
    """Validate a short-lived signed download token and return owner user_id."""
    try:
        payload = decode_access_token(token)
    except Exception as exc:
        raise UnauthorizedException("Invalid or expired download signature.") from exc
    if payload.get("scope") != expected_scope or str(payload.get("resource_id")) != str(
        expected_resource_id
    ):
        raise UnauthorizedException("Download signature does not match target resource.")
    return int(payload["sub"])
