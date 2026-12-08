"""FastAPI routes for PRD 16 Customer Support, Live Chat, Attachments, and FAQs."""

from fastapi import APIRouter, Depends, File, HTTPException, Query, Response, UploadFile, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.modules.support.models import SupportAttachment, SupportTicket
from app.modules.support.schemas import (
    ChatMessageRequest,
    CreateTicketRequest,
    FaqArticleOut,
    FaqFeedbackRequest,
    SupportAttachmentOut,
    SupportConversationOut,
    SupportTicketDetailOut,
    SupportTicketOut,
    TicketReplyRequest,
)
from app.modules.support.service import (
    close_live_chat,
    create_ticket,
    get_faq_article,
    get_live_chat,
    get_ticket_detail,
    list_faqs,
    list_user_tickets,
    reopen_ticket,
    reply_to_ticket,
    send_live_chat_message,
    start_live_chat,
    submit_faq_feedback,
    upload_ticket_attachment,
)
from app.modules.support.storage import read_support_attachment_bytes

support_router = APIRouter(prefix="/support", tags=["Support"])


@support_router.get("/faqs", response_model=list[FaqArticleOut])
def list_faqs_route(
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[FaqArticleOut]:
    """List published Help Center FAQ articles."""
    return [FaqArticleOut.model_validate(a, from_attributes=True) for a in list_faqs(db, category=category)]


@support_router.get("/faqs/search", response_model=list[FaqArticleOut])
def search_faqs_route(
    q: str = Query(default="", max_length=120),
    category: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[FaqArticleOut]:
    """Search Help Center FAQ articles."""
    return [
        FaqArticleOut.model_validate(a, from_attributes=True)
        for a in list_faqs(db, category=category, query=q)
    ]


@support_router.get("/faqs/{article_id}", response_model=FaqArticleOut)
def get_faq_detail_route(
    article_id: int,
    db: Session = Depends(get_db),
) -> FaqArticleOut:
    """Return single Help Center FAQ article."""
    return FaqArticleOut.model_validate(get_faq_article(db, article_id), from_attributes=True)


@support_router.post("/faqs/{article_id}/feedback", response_model=FaqArticleOut)
def rate_faq_route(
    article_id: int,
    payload: FaqFeedbackRequest,
    db: Session = Depends(get_db),
) -> FaqArticleOut:
    """Record helpful/not-helpful feedback on an FAQ article."""
    return FaqArticleOut.model_validate(
        submit_faq_feedback(db, article_id, payload.helpful), from_attributes=True
    )


@support_router.post(
    "/tickets",
    response_model=SupportTicketDetailOut,
    status_code=status.HTTP_201_CREATED,
)
def create_ticket_route(
    payload: CreateTicketRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportTicketDetailOut:
    """Create a new support ticket for authenticated user."""
    return create_ticket(db, current_user, payload)


@support_router.get("/tickets", response_model=list[SupportTicketOut])
def list_tickets_route(
    status_filter: str | None = Query(default=None, alias="status"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[SupportTicketOut]:
    """List support tickets owned by authenticated user."""
    return list_user_tickets(db, current_user.id, status_filter=status_filter)


@support_router.get("/tickets/{ticket_reference}", response_model=SupportTicketDetailOut)
def get_ticket_detail_route(
    ticket_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportTicketDetailOut:
    """Fetch owned ticket conversation and status history."""
    return get_ticket_detail(db, current_user.id, ticket_reference)


@support_router.post(
    "/tickets/{ticket_reference}/messages",
    response_model=SupportTicketDetailOut,
)
def reply_ticket_route(
    ticket_reference: str,
    payload: TicketReplyRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportTicketDetailOut:
    """Send a user reply on an owned support ticket."""
    return reply_to_ticket(db, current_user, ticket_reference, payload.message)


@support_router.post(
    "/tickets/{ticket_reference}/attachments",
    response_model=SupportAttachmentOut,
    status_code=status.HTTP_201_CREATED,
)
async def upload_ticket_attachment_route(
    ticket_reference: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportAttachmentOut:
    """Upload a permitted attachment (PDF, PNG, JPG, WEBP, TXT) to an owned ticket."""
    content = await file.read()
    return upload_ticket_attachment(
        db,
        user=current_user,
        ticket_reference=ticket_reference,
        original_filename=file.filename or "attachment",
        content=content,
    )


@support_router.get("/attachments/{file_reference}")
def download_ticket_attachment_route(
    file_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Response:
    """Authorize owner and serve private ticket attachment."""
    att = db.scalar(
        select(SupportAttachment)
        .join(SupportTicket, SupportAttachment.ticket_id == SupportTicket.id)
        .where(
            SupportAttachment.file_reference == file_reference,
            SupportTicket.user_id == current_user.id,
        )
    )
    if not att:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Attachment not found."
        )
    data = read_support_attachment_bytes(att.file_reference)
    return Response(
        content=data,
        media_type=att.mime_type,
        headers={
            "Content-Disposition": f'attachment; filename="{att.original_filename}"'
        },
    )


@support_router.post(
    "/tickets/{ticket_reference}/reopen",
    response_model=SupportTicketDetailOut,
)
def reopen_ticket_route(
    ticket_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportTicketDetailOut:
    """Reopen a resolved or closed ticket."""
    return reopen_ticket(db, current_user, ticket_reference)


@support_router.post("/chat/start", response_model=SupportConversationOut)
def start_chat_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportConversationOut:
    """Start or retrieve live support conversation with honest agent availability."""
    return start_live_chat(db, current_user)


@support_router.get("/chat/{conversation_reference}", response_model=SupportConversationOut)
def get_chat_route(
    conversation_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportConversationOut:
    """Retrieve owned live chat conversation."""
    return get_live_chat(db, current_user.id, conversation_reference)


@support_router.post(
    "/chat/{conversation_reference}/messages",
    response_model=SupportConversationOut,
)
def send_chat_message_route(
    conversation_reference: str,
    payload: ChatMessageRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportConversationOut:
    """Send message in owned live chat conversation."""
    return send_live_chat_message(
        db, current_user, conversation_reference, payload.message
    )


@support_router.post(
    "/chat/{conversation_reference}/close",
    response_model=SupportConversationOut,
)
def close_chat_route(
    conversation_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> SupportConversationOut:
    """Close owned live chat conversation."""
    return close_live_chat(db, current_user.id, conversation_reference)
