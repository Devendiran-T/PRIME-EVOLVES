"""Email delivery helper for OTP verification and password recovery."""

from email.message import EmailMessage
import smtplib

from app.core.config import get_settings
from app.core.exceptions import AppException
from app.core.logging import get_logger

logger = get_logger(__name__)


def send_auth_email(*, to_email: str, subject: str, body: str) -> None:
    """Send an authentication email via SMTP when email_delivery_enabled is True."""
    settings = get_settings()
    if not settings.email_delivery_enabled:
        return

    if not settings.smtp_host.strip():
        raise AppException(
            "Email delivery is enabled but SMTP_HOST is not configured. Please retry later.",
            status_code=503,
            error_code="EMAIL_DELIVERY_UNCONFIGURED",
        )

    msg = EmailMessage()
    msg["From"] = settings.smtp_from_email
    msg["To"] = to_email
    msg["Subject"] = subject
    msg.set_content(body)

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as client:
            if settings.smtp_use_tls:
                client.starttls()
            if settings.smtp_username:
                client.login(settings.smtp_username, settings.smtp_password)
            client.send_message(msg)
    except Exception as exc:  # noqa: BLE001
        logger.error("Failed to deliver email to %s: %s", to_email, exc)
        raise AppException(
            "Unable to deliver verification email at this time. Please retry.",
            status_code=503,
            error_code="EMAIL_DELIVERY_FAILED",
        ) from exc
