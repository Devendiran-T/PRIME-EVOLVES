"""Configurable transactional and promotional email template & delivery tracking service."""

import secrets
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.modules.notifications.models import (
    NotificationDeliveryLog,
    NotificationPreference,
)

ESSENTIAL_SECURITY_TEMPLATES = {
    "VERIFICATION",
    "PASSWORD_RESET",
    "LOGIN_ALERT",
    "SECURITY_ALERT",
}

TEMPLATES: dict[str, tuple[str, str]] = {
    "WELCOME": (
        "Welcome to PRIME EVOLVES",
        "Your PRIME EVOLVES workspace is ready. Explore sandbox markets, charts, and risk-free demo trading.",
    ),
    "VERIFICATION": (
        "Verify Your PRIME EVOLVES Email",
        "Complete email verification to activate account protections.",
    ),
    "PASSWORD_RESET": (
        "PRIME EVOLVES Password Reset",
        "A password reset was requested for your account. If this was not you, secure your account immediately.",
    ),
    "LOGIN_ALERT": (
        "New Sign-In Detected — PRIME EVOLVES",
        "A new authenticated sign-in occurred on your PRIME EVOLVES workspace.",
    ),
    "DEPOSIT_UPDATE": (
        "PRIME EVOLVES Deposit Status Update",
        "Your sandbox deposit status has been updated.",
    ),
    "WITHDRAWAL_UPDATE": (
        "PRIME EVOLVES Withdrawal Status Update",
        "Your sandbox withdrawal request status has been updated.",
    ),
    "SUPPORT_TICKET_CREATED": (
        "Support Ticket Received — PRIME EVOLVES",
        "We have received your support request and logged a ticket reference.",
    ),
    "SUPPORT_AGENT_REPLY": (
        "New Reply on Your Support Ticket",
        "A support update has been posted on your ticket.",
    ),
}


def render_email_template(
    *, template_name: str, context: dict[str, str] | None = None
) -> tuple[str, str, str]:
    """Return (subject, html_body, text_body) with PRIME EVOLVES branding."""
    ctx = context or {}
    base_subject, base_intro = TEMPLATES.get(
        template_name.upper(),
        ("PRIME EVOLVES Notification", "You have a new update on PRIME EVOLVES."),
    )
    detail = ctx.get("detail", "")
    ref = ctx.get("reference", "")
    text_body = f"{base_subject}\n\n{base_intro}"
    if detail:
        text_body += f"\n\n{detail}"
    if ref:
        text_body += f"\nReference: {ref}"
    text_body += "\n\nPRIME EVOLVES — TRADE · INVEST · GROW"

    html_body = (
        "<div style='background:#0B0F17;color:#FFFFFF;padding:24px;font-family:Inter,sans-serif'>"
        "<div style='max-width:560px;margin:0 auto;border:1px solid #2A3242;border-radius:12px;padding:24px'>"
        "<p style='color:#D6A94F;font-size:12px;font-weight:700;letter-spacing:1.5px;margin:0'>PRIME EVOLVES</p>"
        f"<h2 style='margin:10px 0 8px;font-size:18px;color:#FFFFFF'>{base_subject}</h2>"
        f"<p style='color:#CBD5E1;font-size:14px;line-height:1.5'>{base_intro}</p>"
        + (f"<p style='color:#E2E8F0;font-size:13px'>{detail}</p>" if detail else "")
        + (f"<p style='color:#F5D68B;font-size:12px;font-family:monospace'>Ref: {ref}</p>" if ref else "")
        + "<hr style='border:none;border-top:1px solid #1E293B;margin:20px 0'/>"
        "<p style='color:#64748B;font-size:11px;margin:0'>PRIME EVOLVES — TRADE · INVEST · GROW</p>"
        "</div></div>"
    )
    return base_subject, html_body, text_body


def queue_email_notification(
    *,
    db: Session,
    user_id: int,
    recipient_email: str,
    template_name: str,
    notification_id: int | None = None,
    category: str = "ACCOUNT",
    context: dict[str, str] | None = None,
) -> NotificationDeliveryLog:
    """Record auditable email delivery attempt respecting user consent/preferences."""
    tmpl = template_name.upper()
    pref = db.scalar(
        select(NotificationPreference).where(
            NotificationPreference.user_id == user_id,
            NotificationPreference.channel == "EMAIL",
            NotificationPreference.category == category.upper(),
        )
    )
    if (
        tmpl not in ESSENTIAL_SECURITY_TEMPLATES
        and pref is not None
        and not pref.is_enabled
    ):
        log = NotificationDeliveryLog(
            notification_id=notification_id,
            user_id=user_id,
            email_reference=f"EML-{secrets.token_hex(5).upper()}",
            channel="EMAIL",
            template_name=tmpl,
            recipient=recipient_email,
            delivery_status="SUPPRESSED_BY_PREFERENCE",
            retry_count=0,
            created_at=datetime.now(timezone.utc),
        )
        db.add(log)
        db.flush()
        return log

    render_email_template(template_name=tmpl, context=context)
    now = datetime.now(timezone.utc)
    # Sandbox mode queues/logs delivery without claiming external SMTP delivery unless configured
    log = NotificationDeliveryLog(
        notification_id=notification_id,
        user_id=user_id,
        email_reference=f"EML-{secrets.token_hex(5).upper()}",
        channel="EMAIL",
        template_name=tmpl,
        recipient=recipient_email,
        provider_reference="SANDBOX_LOG_ONLY",
        delivery_status="LOGGED_SANDBOX",
        retry_count=0,
        sent_at=now,
        created_at=now,
    )
    db.add(log)
    db.flush()
    return log
