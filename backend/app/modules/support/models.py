"""PRD 16 Support Tickets, Messages, Attachments, Live Chat, and FAQs ORM models."""

from datetime import datetime

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class SupportTicket(Base, TimestampMixin):
    """User customer support ticket with status audit trail."""

    __tablename__ = "support_tickets"
    __table_args__ = (
        Index("ix_support_tickets_user_status", "user_id", "status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    ticket_reference: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False
    )
    subject: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(48), nullable=False)
    priority: Mapped[str] = mapped_column(String(24), nullable=False, default="NORMAL")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="OPEN")
    assigned_agent_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    related_reference: Mapped[str | None] = mapped_column(String(80), nullable=True)
    resolved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    messages: Mapped[list["SupportMessage"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )
    attachments: Mapped[list["SupportAttachment"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )
    status_history: Mapped[list["SupportTicketStatusHistory"]] = relationship(
        back_populates="ticket", cascade="all, delete-orphan"
    )


class SupportMessage(Base):
    """Ticket or conversation message (internal notes hidden from end users)."""

    __tablename__ = "support_messages"
    __table_args__ = (
        Index("ix_support_messages_ticket_created", "ticket_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=True
    )
    conversation_id: Mapped[int | None] = mapped_column(
        PKType,
        ForeignKey("support_conversations.id", ondelete="CASCADE"),
        nullable=True,
    )
    sender_user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    sender_type: Mapped[str] = mapped_column(
        String(24), nullable=False, default="USER"
    )  # USER | AGENT | SYSTEM
    message_content: Mapped[str] = mapped_column(Text, nullable=False)
    is_internal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    ticket: Mapped["SupportTicket | None"] = relationship(back_populates="messages")


class SupportAttachment(Base):
    """Private support attachment metadata (files stored outside public webroot)."""

    __tablename__ = "support_attachments"
    __table_args__ = (
        Index("ix_support_attachments_ticket_id", "ticket_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False
    )
    message_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("support_messages.id", ondelete="SET NULL"), nullable=True
    )
    file_reference: Mapped[str] = mapped_column(
        String(120), unique=True, nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    uploaded_by: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    ticket: Mapped["SupportTicket"] = relationship(back_populates="attachments")


class SupportConversation(Base, TimestampMixin):
    """Live chat conversation session with availability & queue state."""

    __tablename__ = "support_conversations"
    __table_args__ = (
        Index("ix_support_conv_user_status", "user_id", "status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    conversation_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    assigned_agent_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="QUEUED"
    )  # QUEUED | ACTIVE | CLOSED
    queue_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    closed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class SupportFaqArticle(Base, TimestampMixin):
    """Searchable Help Center FAQ article."""

    __tablename__ = "support_faq_articles"
    __table_args__ = (
        Index("ix_support_faq_cat_pub", "category", "publication_status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    category: Mapped[str] = mapped_column(String(64), nullable=False)
    summary: Mapped[str] = mapped_column(String(400), nullable=False)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    helpful_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    not_helpful_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    publication_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="PUBLISHED"
    )


class SupportTicketStatusHistory(Base):
    """Immutable audit log for ticket status transitions."""

    __tablename__ = "support_ticket_status_history"
    __table_args__ = (
        Index("ix_support_ticket_hist_tid", "ticket_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    ticket_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("support_tickets.id", ondelete="CASCADE"), nullable=False
    )
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    changed_by: Mapped[str] = mapped_column(String(64), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    ticket: Mapped["SupportTicket"] = relationship(back_populates="status_history")
