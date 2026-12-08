"""KYC submissions, encrypted document references, review history, and notifications."""

from datetime import date, datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class KycSubmission(Base, TimestampMixin):
    """User KYC verification submission lifecycle record."""

    __tablename__ = "kyc_submissions"
    __table_args__ = (
        Index("ix_kyc_submissions_user_status", "user_id", "verification_status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    submission_reference: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False
    )
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="INCOMPLETE"
    )
    identity_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="NOT_STARTED"
    )
    address_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="NOT_STARTED"
    )
    personal_details_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )
    document_metadata_json: Mapped[dict[str, Any] | None] = mapped_column(
        JSON, nullable=True
    )
    review_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    submitted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    reviewed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    documents: Mapped[list["KycDocument"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )
    reviews: Mapped[list["KycReviewHistory"]] = relationship(
        back_populates="submission", cascade="all, delete-orphan"
    )


class KycDocument(Base, TimestampMixin):
    """Private encrypted KYC document reference owned by a user."""

    __tablename__ = "kyc_documents"
    __table_args__ = (
        Index("ix_kyc_documents_user_id", "user_id"),
        Index("ix_kyc_documents_submission_id", "submission_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    submission_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("kyc_submissions.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    document_type: Mapped[str] = mapped_column(String(64), nullable=False)
    document_category: Mapped[str] = mapped_column(String(32), nullable=False)
    storage_reference: Mapped[str] = mapped_column(
        String(255), unique=True, nullable=False
    )
    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    mime_type: Mapped[str] = mapped_column(String(100), nullable=False)
    file_size: Mapped[int] = mapped_column(Integer, nullable=False)
    document_expiry_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    document_issue_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    document_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="UPLOADED"
    )
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    submission: Mapped["KycSubmission"] = relationship(back_populates="documents")


class KycReviewHistory(Base):
    """Immutable audit trail of KYC status transitions and reviewer reasons."""

    __tablename__ = "kyc_review_history"
    __table_args__ = (
        Index("ix_kyc_review_history_submission", "submission_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    submission_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("kyc_submissions.id", ondelete="RESTRICT"), nullable=False
    )
    reviewer_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=True
    )
    previous_status: Mapped[str] = mapped_column(String(32), nullable=False)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    review_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    submission: Mapped["KycSubmission"] = relationship(back_populates="reviews")


class UserNotification(Base, TimestampMixin):
    """Persisted in-app notifications with deduplication event keys."""

    __tablename__ = "user_notifications"
    __table_args__ = (
        UniqueConstraint("user_id", "event_key", name="uq_user_notifications_event_key"),
        Index("ix_user_notifications_user_read", "user_id", "is_read"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    event_key: Mapped[str] = mapped_column(String(128), nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False, default="KYC")
    title: Mapped[str] = mapped_column(String(150), nullable=False)
    message: Mapped[str] = mapped_column(String(500), nullable=False)
    tone: Mapped[str] = mapped_column(String(24), nullable=False, default="gold")
    is_read: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
