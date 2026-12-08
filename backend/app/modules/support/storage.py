"""Secure private attachment validation and storage outside public webroot."""

import os
import secrets
from pathlib import Path

from fastapi import HTTPException, status

PRIVATE_ATTACHMENTS_DIR = (
    Path(__file__).resolve().parents[3] / "private_storage" / "support_attachments"
)
MAX_ATTACHMENT_BYTES = 5 * 1024 * 1024  # 5 MB

ALLOWED_EXTENSIONS = {".pdf", ".png", ".jpg", ".jpeg", ".webp", ".txt"}


def _detect_mime_from_bytes(ext: str, content: bytes) -> str:
    """Inspect magic bytes so spoofed browser MIME types or executables are rejected."""
    if ext == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match PDF signature.",
            )
        return "application/pdf"
    if ext == ".png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match PNG signature.",
            )
        return "image/png"
    if ext in {".jpg", ".jpeg"}:
        if not content.startswith(b"\xff\xd8\xff"):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match JPEG signature.",
            )
        return "image/jpeg"
    if ext == ".webp":
        if len(content) < 12 or content[:4] != b"RIFF" or content[8:12] != b"WEBP":
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="File content does not match WEBP signature.",
            )
        return "image/webp"
    if ext == ".txt":
        try:
            content.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Text attachment must be valid UTF-8.",
            ) from exc
        return "text/plain"
    raise HTTPException(
        status_code=status.HTTP_400_BAD_REQUEST,
        detail="Unsupported attachment file type.",
    )


def save_support_attachment(
    *, original_filename: str, content: bytes
) -> tuple[str, str, str, int]:
    """Validate and persist an attachment safely outside public static paths."""
    if not content or len(content) > MAX_ATTACHMENT_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Attachment must be between 1 byte and 5 MB.",
        )

    safe_name = os.path.basename(original_filename or "attachment")
    ext = Path(safe_name).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File extension {ext or '(none)'} is not permitted. Allowed: PDF, PNG, JPG, WEBP, TXT.",
        )

    mime_type = _detect_mime_from_bytes(ext, content)
    PRIVATE_ATTACHMENTS_DIR.mkdir(parents=True, exist_ok=True)
    file_ref = f"sup_att_{secrets.token_hex(12)}{ext}"
    dest = (PRIVATE_ATTACHMENTS_DIR / file_ref).resolve()
    if dest.parent != PRIVATE_ATTACHMENTS_DIR.resolve():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid file path."
        )
    dest.write_bytes(content)
    return file_ref, safe_name[:255], mime_type, len(content)


def read_support_attachment_bytes(file_reference: str) -> bytes:
    """Safely read stored attachment bytes after ownership verification."""
    safe_ref = os.path.basename(file_reference)
    target = (PRIVATE_ATTACHMENTS_DIR / safe_ref).resolve()
    if (
        target.parent != PRIVATE_ATTACHMENTS_DIR.resolve()
        or not target.exists()
        or not target.is_file()
    ):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Attachment file missing."
        )
    return target.read_bytes()
