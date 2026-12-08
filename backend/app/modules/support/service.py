"""PRD 16 Support Tickets, Live Chat, Attachments, and Help Center FAQs services."""

import secrets
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy import desc, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.system import AuditLog
from app.models.user import User
from app.modules.notifications.email_service import queue_email_notification
from app.modules.notifications.service import create_idempotent_notification
from app.modules.support.models import (
    SupportAttachment,
    SupportConversation,
    SupportFaqArticle,
    SupportMessage,
    SupportTicket,
    SupportTicketStatusHistory,
)
from app.modules.support.schemas import (
    CreateTicketRequest,
    SupportAttachmentOut,
    SupportConversationOut,
    SupportMessageOut,
    SupportTicketDetailOut,
    SupportTicketOut,
    TicketStatusHistoryOut,
)
from app.modules.support.storage import save_support_attachment

SEED_FAQS = [
    {
        "title": "How Demo Trading & Virtual Funds Work",
        "category": "Getting Started",
        "summary": "Understand virtual demo balances, stake reservation, and risk-free settlement.",
        "content": "PRIME EVOLVES provides an isolated DEMO wallet for risk-free trading practice. Demo funds cannot be withdrawn or transferred into real-money balances.",
    },
    {
        "title": "Understanding LIVE vs. OTC Market Feeds",
        "category": "LIVE and OTC Markets",
        "summary": "Why LIVE exchange feeds and simulated OTC feeds remain strictly separated.",
        "content": "LIVE markets reflect configured external feeds while OTC markets run independently on separate schedules and identifiers. Trade histories never mix LIVE and OTC execution records.",
    },
    {
        "title": "Sandbox Deposits & Payment Verification",
        "category": "Deposits",
        "summary": "How sandbox gateway sessions and signed webhook confirmations work.",
        "content": "Deposits in sandbox mode simulate payment gateway verification using HMAC-SHA256 callbacks and credit an isolated Sandbox Funding Wallet separately from your Demo balance.",
    },
    {
        "title": "Sandbox Withdrawals & Payout Destinations",
        "category": "Withdrawals",
        "summary": "Adding encrypted payout destinations, verification, and atomic fund reservations.",
        "content": "Payout destinations are encrypted at rest and masked in the UI. Eligible sandbox withdrawal requests reserve funds atomically and release them via compensating ledger entries if failed or cancelled.",
    },
    {
        "title": "Promotional Bonuses & Referral Rules",
        "category": "Bonuses and Promotions",
        "summary": "Non-withdrawable promotional credits and referral attribution policies.",
        "content": "Promotional rewards and referral credits are issued in sandbox mode only and remain strictly non-withdrawable and separate from cash and demo balances.",
    },
    {
        "title": "Account Security & Notification Controls",
        "category": "Security",
        "summary": "Essential security alerts, password policies, and notification preferences.",
        "content": "Essential security alerts (such as verification, password resets, and login notices) remain active to protect your account even if optional marketing messages are disabled.",
    },
]


def ensure_faq_seed(db: Session) -> None:
    """Idempotently seed Help Center FAQ articles."""
    existing = set(db.scalars(select(SupportFaqArticle.title)).all())
    added = False
    for spec in SEED_FAQS:
        if spec["title"] not in existing:
            db.add(SupportFaqArticle(**spec, publication_status="PUBLISHED"))
            added = True
    if added:
        db.commit()


def _ticket_out(t: SupportTicket) -> SupportTicketOut:
    return SupportTicketOut(
        id=t.id,
        ticket_reference=t.ticket_reference,
        subject=t.subject,
        category=t.category,
        priority=t.priority,
        status=t.status,
        related_reference=t.related_reference,
        created_at=t.created_at,
        updated_at=t.updated_at,
        resolved_at=t.resolved_at,
        closed_at=t.closed_at,
    )


def create_ticket(
    db: Session, user: User, payload: CreateTicketRequest
) -> SupportTicketDetailOut:
    """Create a support ticket, initial user message, status audit, and notification."""
    now = datetime.now(timezone.utc)
    ref = f"SUP-{now.strftime('%Y')}-{secrets.token_hex(4).upper()}"
    ticket = SupportTicket(
        user_id=user.id,
        ticket_reference=ref,
        subject=payload.subject.strip(),
        category=payload.category.strip().upper(),
        priority=payload.priority,
        status="OPEN",
        related_reference=payload.related_reference.strip()
        if payload.related_reference
        else None,
    )
    db.add(ticket)
    db.flush()

    db.add(
        SupportMessage(
            ticket_id=ticket.id,
            sender_user_id=user.id,
            sender_type="USER",
            message_content=payload.description.strip(),
            is_internal=False,
            created_at=now,
        )
    )
    db.add(
        SupportTicketStatusHistory(
            ticket_id=ticket.id,
            previous_status=None,
            new_status="OPEN",
            changed_by=f"USER:{user.id}",
            reason="Ticket submitted by user",
            created_at=now,
        )
    )
    notif = create_idempotent_notification(
        db,
        user_id=user.id,
        category="SUPPORT",
        title="Support Ticket Created",
        message=f"Ticket {ref} ({ticket.subject}) has been logged.",
        tone="gold",
    )
    queue_email_notification(
        db=db,
        user_id=user.id,
        recipient_email=user.email,
        template_name="SUPPORT_TICKET_CREATED",
        notification_id=notif.id,
        category="SUPPORT",
        context={"reference": ref, "detail": ticket.subject},
    )
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="SUPPORT_TICKET_CREATED",
            resource_type="support_ticket",
            resource_id=ref,
            details={"category": ticket.category, "priority": ticket.priority},
        )
    )
    db.commit()
    return get_ticket_detail(db, user.id, ref)


def list_user_tickets(
    db: Session, user_id: int, status_filter: str | None = None
) -> list[SupportTicketOut]:
    """List tickets belonging to authenticated user."""
    stmt = select(SupportTicket).where(SupportTicket.user_id == user_id)
    if status_filter:
        stmt = stmt.where(SupportTicket.status == status_filter.strip().upper())
    rows = db.scalars(stmt.order_by(desc(SupportTicket.updated_at), desc(SupportTicket.id))).all()
    return [_ticket_out(r) for r in rows]


def get_ticket_detail(
    db: Session, user_id: int, ticket_reference: str
) -> SupportTicketDetailOut:
    """Fetch owned ticket details, strictly excluding internal agent notes."""
    ticket = db.scalar(
        select(SupportTicket)
        .options(
            selectinload(SupportTicket.messages),
            selectinload(SupportTicket.attachments),
            selectinload(SupportTicket.status_history),
        )
        .where(
            SupportTicket.user_id == user_id,
            SupportTicket.ticket_reference == ticket_reference,
        )
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Support ticket not found."
        )

    public_messages = [
        SupportMessageOut(
            id=m.id,
            sender_type=m.sender_type,
            message_content=m.message_content,
            created_at=m.created_at,
        )
        for m in sorted(ticket.messages, key=lambda item: item.id)
        if not m.is_internal
    ]
    atts = [
        SupportAttachmentOut(
            id=a.id,
            file_reference=a.file_reference,
            original_filename=a.original_filename,
            mime_type=a.mime_type,
            file_size=a.file_size,
            created_at=a.created_at,
        )
        for a in sorted(ticket.attachments, key=lambda item: item.id)
    ]
    hist = [
        TicketStatusHistoryOut(
            previous_status=h.previous_status,
            new_status=h.new_status,
            changed_by=h.changed_by,
            reason=h.reason,
            created_at=h.created_at,
        )
        for h in sorted(ticket.status_history, key=lambda item: item.id)
    ]
    return SupportTicketDetailOut(
        **_ticket_out(ticket).model_dump(),
        messages=public_messages,
        attachments=atts,
        status_history=hist,
    )


def reply_to_ticket(
    db: Session, user: User, ticket_reference: str, message: str
) -> SupportTicketDetailOut:
    """Append a user reply to an owned non-closed ticket."""
    ticket = db.scalar(
        select(SupportTicket).where(
            SupportTicket.user_id == user.id,
            SupportTicket.ticket_reference == ticket_reference,
        )
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Support ticket not found."
        )
    if ticket.status == "CLOSED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Closed tickets must be reopened before replying.",
        )

    now = datetime.now(timezone.utc)
    db.add(
        SupportMessage(
            ticket_id=ticket.id,
            sender_user_id=user.id,
            sender_type="USER",
            message_content=message.strip(),
            is_internal=False,
            created_at=now,
        )
    )
    if ticket.status == "WAITING_FOR_USER":
        prev = ticket.status
        ticket.status = "IN_PROGRESS"
        db.add(
            SupportTicketStatusHistory(
                ticket_id=ticket.id,
                previous_status=prev,
                new_status="IN_PROGRESS",
                changed_by=f"USER:{user.id}",
                reason="User replied",
                created_at=now,
            )
        )
    db.commit()
    db.expire(ticket)
    return get_ticket_detail(db, user.id, ticket_reference)


def upload_ticket_attachment(
    db: Session,
    *,
    user: User,
    ticket_reference: str,
    original_filename: str,
    content: bytes,
) -> SupportAttachmentOut:
    """Validate and attach a private file to an owned support ticket."""
    ticket = db.scalar(
        select(SupportTicket).where(
            SupportTicket.user_id == user.id,
            SupportTicket.ticket_reference == ticket_reference,
        )
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Support ticket not found."
        )

    file_ref, safe_name, mime_type, size = save_support_attachment(
        original_filename=original_filename, content=content
    )
    att = SupportAttachment(
        ticket_id=ticket.id,
        file_reference=file_ref,
        original_filename=safe_name,
        mime_type=mime_type,
        file_size=size,
        uploaded_by=user.id,
        created_at=datetime.now(timezone.utc),
    )
    db.add(att)
    db.commit()
    db.refresh(att)
    return SupportAttachmentOut(
        id=att.id,
        file_reference=att.file_reference,
        original_filename=att.original_filename,
        mime_type=att.mime_type,
        file_size=att.file_size,
        created_at=att.created_at,
    )


def reopen_ticket(
    db: Session, user: User, ticket_reference: str
) -> SupportTicketDetailOut:
    """Allow owner to reopen a resolved or closed ticket while preserving messages."""
    ticket = db.scalar(
        select(SupportTicket).where(
            SupportTicket.user_id == user.id,
            SupportTicket.ticket_reference == ticket_reference,
        )
    )
    if not ticket:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Support ticket not found."
        )
    if ticket.status not in {"RESOLVED", "CLOSED"}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Only resolved or closed tickets can be reopened.",
        )
    prev = ticket.status
    ticket.status = "REOPENED"
    db.add(
        SupportTicketStatusHistory(
            ticket_id=ticket.id,
            previous_status=prev,
            new_status="REOPENED",
            changed_by=f"USER:{user.id}",
            reason="Reopened by user",
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    db.expire(ticket)
    return get_ticket_detail(db, user.id, ticket_reference)


def _conversation_out(db: Session, conv: SupportConversation) -> SupportConversationOut:
    msgs = db.scalars(
        select(SupportMessage)
        .where(
            SupportMessage.conversation_id == conv.id,
            SupportMessage.is_internal.is_(False),
        )
        .order_by(SupportMessage.id.asc())
    ).all()
    agent_online = conv.assigned_agent_id is not None and conv.status == "ACTIVE"
    avail_msg = (
        "Connected to a support representative."
        if agent_online
        else "No live support agents are currently online. Your conversation is queued, or you may submit a support ticket for tracked follow-up."
    )
    return SupportConversationOut(
        conversation_reference=conv.conversation_reference,
        status=conv.status,
        agent_available=agent_online,
        queue_position=conv.queue_position,
        availability_message=avail_msg,
        messages=[
            SupportMessageOut(
                id=m.id,
                sender_type=m.sender_type,
                message_content=m.message_content,
                created_at=m.created_at,
            )
            for m in msgs
        ],
        created_at=conv.created_at,
    )


def start_live_chat(db: Session, user: User) -> SupportConversationOut:
    """Retrieve active/queued chat or create a new queued conversation honestly."""
    existing = db.scalar(
        select(SupportConversation).where(
            SupportConversation.user_id == user.id,
            SupportConversation.status.in_(["QUEUED", "ACTIVE"]),
        )
    )
    if existing:
        return _conversation_out(db, existing)

    conv = SupportConversation(
        user_id=user.id,
        conversation_reference=f"CHAT-{secrets.token_hex(4).upper()}",
        assigned_agent_id=None,
        status="QUEUED",
        queue_position=1,
    )
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _conversation_out(db, conv)


def get_live_chat(
    db: Session, user_id: int, conversation_reference: str
) -> SupportConversationOut:
    conv = db.scalar(
        select(SupportConversation).where(
            SupportConversation.user_id == user_id,
            SupportConversation.conversation_reference == conversation_reference,
        )
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found."
        )
    return _conversation_out(db, conv)


def send_live_chat_message(
    db: Session, user: User, conversation_reference: str, message: str
) -> SupportConversationOut:
    conv = db.scalar(
        select(SupportConversation).where(
            SupportConversation.user_id == user.id,
            SupportConversation.conversation_reference == conversation_reference,
        )
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found."
        )
    if conv.status == "CLOSED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Conversation is already closed.",
        )
    db.add(
        SupportMessage(
            conversation_id=conv.id,
            sender_user_id=user.id,
            sender_type="USER",
            message_content=message.strip(),
            is_internal=False,
            created_at=datetime.now(timezone.utc),
        )
    )
    db.commit()
    return _conversation_out(db, conv)


def close_live_chat(
    db: Session, user_id: int, conversation_reference: str
) -> SupportConversationOut:
    conv = db.scalar(
        select(SupportConversation).where(
            SupportConversation.user_id == user_id,
            SupportConversation.conversation_reference == conversation_reference,
        )
    )
    if not conv:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Conversation not found."
        )
    conv.status = "CLOSED"
    conv.closed_at = datetime.now(timezone.utc)
    db.commit()
    return _conversation_out(db, conv)


def list_faqs(
    db: Session, *, category: str | None = None, query: str | None = None
) -> list[SupportFaqArticle]:
    """List or search published Help Center FAQ articles."""
    ensure_faq_seed(db)
    stmt = select(SupportFaqArticle).where(
        SupportFaqArticle.publication_status == "PUBLISHED"
    )
    if category:
        stmt = stmt.where(SupportFaqArticle.category == category)
    if query and query.strip():
        pat = f"%{query.strip()}%"
        stmt = stmt.where(
            or_(
                SupportFaqArticle.title.ilike(pat),
                SupportFaqArticle.summary.ilike(pat),
                SupportFaqArticle.content.ilike(pat),
            )
        )
    return list(db.scalars(stmt.order_by(SupportFaqArticle.id.asc())).all())


def get_faq_article(db: Session, article_id: int) -> SupportFaqArticle:
    ensure_faq_seed(db)
    art = db.scalar(
        select(SupportFaqArticle).where(
            SupportFaqArticle.id == article_id,
            SupportFaqArticle.publication_status == "PUBLISHED",
        )
    )
    if not art:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="FAQ article not found."
        )
    return art


def submit_faq_feedback(
    db: Session, article_id: int, helpful: bool
) -> SupportFaqArticle:
    art = get_faq_article(db, article_id)
    if helpful:
        art.helpful_count += 1
    else:
        art.not_helpful_count += 1
    db.commit()
    db.refresh(art)
    return art
