"""PRD 16 tests: Notifications, preferences, email delivery, support tickets, attachments, live chat, and FAQs."""

from datetime import datetime, timezone

from sqlalchemy import select

from app.models.user import User
from app.modules.notifications.email_service import queue_email_notification
from app.modules.notifications.service import create_idempotent_notification
from app.modules.support.models import SupportMessage, SupportTicket


def _register_and_login(client, db_session, email: str, password: str = "StrongPass123!") -> tuple[str, int]:
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": email,
            "password": password,
            "confirm_password": password,
            "full_name": "Support Tester",
            "country": "US",
            "terms_accepted": True,
        },
    )
    assert reg.status_code in (200, 201), reg.text
    user = db_session.scalar(select(User).where(User.email == email))
    assert user is not None
    user.email_verified = True
    user.status = "ACTIVE"
    db_session.commit()
    login = client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": password},
    )
    assert login.status_code == 200, login.text
    return login.json()["access_token"], user.id


def _headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_prd16_notifications_preferences_and_email_delivery(client, db_session):
    token, user_id = _register_and_login(client, db_session, "notif_user@example.com")

    # Idempotent notification creation
    n1 = create_idempotent_notification(
        db_session,
        user_id=user_id,
        category="DEPOSIT",
        title="Deposit Verified",
        message="Sandbox deposit DEP-001 credited.",
        event_key="dep_001_credited",
    )
    n2 = create_idempotent_notification(
        db_session,
        user_id=user_id,
        category="DEPOSIT",
        title="Deposit Verified",
        message="Sandbox deposit DEP-001 credited.",
        event_key="dep_001_credited",
    )
    db_session.commit()
    assert n1.id == n2.id

    unread = client.get("/api/v1/notifications/unread-count", headers=_headers(token)).json()
    assert unread["unread_count"] == 1

    # Filter by category
    lst = client.get("/api/v1/notifications?category=DEPOSIT", headers=_headers(token)).json()
    assert len(lst) == 1

    # Mark read & unread
    assert client.patch(f"/api/v1/notifications/{n1.id}/read", headers=_headers(token)).status_code == 200
    assert client.get("/api/v1/notifications/unread-count", headers=_headers(token)).json()["unread_count"] == 0
    assert client.patch(f"/api/v1/notifications/{n1.id}/unread", headers=_headers(token)).status_code == 200
    assert client.get("/api/v1/notifications/unread-count", headers=_headers(token)).json()["unread_count"] == 1

    # Mark all read
    assert client.post("/api/v1/notifications/mark-all-read", headers=_headers(token)).status_code == 200
    assert client.get("/api/v1/notifications/unread-count", headers=_headers(token)).json()["unread_count"] == 0

    # Preferences: cannot disable essential SECURITY email
    prefs = client.get("/api/v1/notifications/preferences", headers=_headers(token))
    assert prefs.status_code == 200
    sec_fail = client.put(
        "/api/v1/notifications/preferences",
        headers=_headers(token),
        json={"preferences": [{"channel": "EMAIL", "category": "SECURITY", "is_enabled": False}]},
    )
    assert sec_fail.status_code == 400

    # Marketing opt-out suppresses marketing email while security email logs normally
    assert client.put(
        "/api/v1/notifications/preferences",
        headers=_headers(token),
        json={"preferences": [{"channel": "EMAIL", "category": "MARKETING", "is_enabled": False}]},
    ).status_code == 200

    mkt_log = queue_email_notification(
        db=db_session,
        user_id=user_id,
        recipient_email="notif_user@example.com",
        template_name="WELCOME",
        category="MARKETING",
    )
    sec_log = queue_email_notification(
        db=db_session,
        user_id=user_id,
        recipient_email="notif_user@example.com",
        template_name="LOGIN_ALERT",
        category="SECURITY",
    )
    db_session.commit()
    assert mkt_log.delivery_status == "SUPPRESSED_BY_PREFERENCE"
    assert sec_log.delivery_status == "LOGGED_SANDBOX"


def test_prd16_support_tickets_attachments_chat_faqs_and_security(client, db_session):
    token_a, _ = _register_and_login(client, db_session, "sup_a@example.com")
    token_b, _ = _register_and_login(client, db_session, "sup_b@example.com")

    # Create ticket
    created = client.post(
        "/api/v1/support/tickets",
        headers=_headers(token_a),
        json={
            "subject": "Question about OTC feed schedule",
            "category": "MARKET_DATA",
            "priority": "NORMAL",
            "description": "Could you confirm OTC market schedule details?",
            "related_reference": "DEP-20261208-001",
        },
    )
    assert created.status_code == 201, created.text
    t_ref = created.json()["ticket_reference"]
    assert t_ref.startswith("SUP-")

    # Inject an internal agent note in DB -> must NEVER appear to User A
    t_row = db_session.scalar(select(SupportTicket).where(SupportTicket.ticket_reference == t_ref))
    assert t_row is not None
    db_session.add(
        SupportMessage(
            ticket_id=t_row.id,
            sender_user_id=t_row.user_id,
            sender_type="AGENT",
            message_content="INTERNAL RISK NOTE: Do not expose to user",
            is_internal=True,
            created_at=datetime.now(timezone.utc),
        )
    )
    db_session.commit()

    detail_a = client.get(f"/api/v1/support/tickets/{t_ref}", headers=_headers(token_a))
    assert detail_a.status_code == 200
    assert "INTERNAL RISK NOTE" not in detail_a.text

    # Reply to ticket
    rep = client.post(
        f"/api/v1/support/tickets/{t_ref}/messages",
        headers=_headers(token_a),
        json={"message": "Following up with additional context."},
    )
    assert rep.status_code == 200
    assert len(rep.json()["messages"]) == 2

    # Valid .txt attachment succeeds; fake/executable rejected
    att_ok = client.post(
        f"/api/v1/support/tickets/{t_ref}/attachments",
        headers=_headers(token_a),
        files={"file": ("notes.txt", b"Sample diagnostic log", "text/plain")},
    )
    assert att_ok.status_code == 201, att_ok.text
    file_ref = att_ok.json()["file_reference"]

    att_bad_ext = client.post(
        f"/api/v1/support/tickets/{t_ref}/attachments",
        headers=_headers(token_a),
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert att_bad_ext.status_code == 400

    att_spoof = client.post(
        f"/api/v1/support/tickets/{t_ref}/attachments",
        headers=_headers(token_a),
        files={"file": ("fake.pdf", b"not actually a pdf", "application/pdf")},
    )
    assert att_spoof.status_code == 400

    # User A downloads own attachment; User B blocked from ticket & attachment (404)
    assert client.get(f"/api/v1/support/attachments/{file_ref}", headers=_headers(token_a)).status_code == 200
    assert client.get(f"/api/v1/support/tickets/{t_ref}", headers=_headers(token_b)).status_code == 404
    assert client.get(f"/api/v1/support/attachments/{file_ref}", headers=_headers(token_b)).status_code == 404

    # Live chat honest availability & close
    chat = client.post("/api/v1/support/chat/start", headers=_headers(token_a))
    assert chat.status_code == 200
    c_ref = chat.json()["conversation_reference"]
    assert chat.json()["agent_available"] is False
    assert client.post(
        f"/api/v1/support/chat/{c_ref}/messages",
        headers=_headers(token_a),
        json={"message": "Hello, is anyone available?"},
    ).status_code == 200
    closed = client.post(f"/api/v1/support/chat/{c_ref}/close", headers=_headers(token_a))
    assert closed.status_code == 200
    assert closed.json()["status"] == "CLOSED"

    # FAQs search & feedback
    faqs = client.get("/api/v1/support/faqs/search?q=OTC")
    assert faqs.status_code == 200
    assert len(faqs.json()) >= 1
    faq_id = faqs.json()[0]["id"]
    assert client.post(f"/api/v1/support/faqs/{faq_id}/feedback", json={"helpful": True}).status_code == 200
