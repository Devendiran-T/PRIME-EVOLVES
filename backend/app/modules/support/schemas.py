"""Pydantic schemas for PRD 16 Support Tickets, Live Chat, Attachments, and FAQs."""

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class CreateTicketRequest(BaseModel):
    subject: str = Field(min_length=3, max_length=200)
    category: str = Field(min_length=2, max_length=48)
    priority: Literal["LOW", "NORMAL", "HIGH", "URGENT"] = "NORMAL"
    description: str = Field(min_length=5, max_length=4000)
    related_reference: str | None = Field(default=None, max_length=80)


class TicketReplyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class SupportMessageOut(BaseModel):
    id: int
    sender_type: str
    message_content: str
    created_at: datetime


class SupportAttachmentOut(BaseModel):
    id: int
    file_reference: str
    original_filename: str
    mime_type: str
    file_size: int
    created_at: datetime


class TicketStatusHistoryOut(BaseModel):
    previous_status: str | None
    new_status: str
    changed_by: str
    reason: str | None
    created_at: datetime


class SupportTicketOut(BaseModel):
    id: int
    ticket_reference: str
    subject: str
    category: str
    priority: str
    status: str
    related_reference: str | None
    created_at: datetime
    updated_at: datetime
    resolved_at: datetime | None
    closed_at: datetime | None


class SupportTicketDetailOut(SupportTicketOut):
    messages: list[SupportMessageOut] = []
    attachments: list[SupportAttachmentOut] = []
    status_history: list[TicketStatusHistoryOut] = []


class SupportConversationOut(BaseModel):
    conversation_reference: str
    status: str
    agent_available: bool
    queue_position: int | None
    availability_message: str
    messages: list[SupportMessageOut] = []
    created_at: datetime


class ChatMessageRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)


class FaqArticleOut(BaseModel):
    id: int
    title: str
    category: str
    summary: str
    content: str
    helpful_count: int
    not_helpful_count: int
    updated_at: datetime


class FaqFeedbackRequest(BaseModel):
    helpful: bool
