"""PRD 18 Compliance Approval Gates and User Privacy Request ORM models."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Index, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class ComplianceApprovalGate(Base, TimestampMixin):
    """Independently enforced legal/regulatory production release gate."""

    __tablename__ = "compliance_approval_gates"
    __table_args__ = (
        Index("ix_compliance_gates_status", "approval_status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    gate_code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    gate_name: Mapped[str] = mapped_column(String(160), nullable=False)
    approval_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="DISABLED"
    )
    is_approved: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    approval_authority: Mapped[str] = mapped_column(
        String(160), nullable=False, default="LEGAL_AND_REGULATORY_REVIEW_BOARD"
    )
    jurisdiction: Mapped[str] = mapped_column(
        String(120),
        nullable=False,
        default="GLOBAL_PENDING_JURISDICTION_REVIEW (INDIA_LEGAL_REVIEW_REQUIRED)",
    )
    effective_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    review_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    evidence_reference: Mapped[str | None] = mapped_column(String(160), nullable=True)
    notes: Mapped[str] = mapped_column(Text, nullable=False)

    audits: Mapped[list["ComplianceGateAudit"]] = relationship(
        back_populates="gate",
        cascade="all, delete-orphan",
    )


class ComplianceGateAudit(Base, TimestampMixin):
    """Immutable audit log for compliance gate checks and release-board reviews."""

    __tablename__ = "compliance_gate_audits"
    __table_args__ = (
        Index("ix_compliance_gate_audits_gate_created", "gate_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    gate_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("compliance_approval_gates.id", ondelete="RESTRICT"),
        nullable=False,
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    actor_reference: Mapped[str] = mapped_column(String(120), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    evidence_reference: Mapped[str | None] = mapped_column(String(160), nullable=True)
    details: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    gate: Mapped["ComplianceApprovalGate"] = relationship(back_populates="audits")


class UserPrivacyRequest(Base, TimestampMixin):
    """Tracked user privacy request (data export, correction, deletion review)."""

    __tablename__ = "user_privacy_requests"
    __table_args__ = (
        Index("ix_privacy_requests_user_created", "user_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    request_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    request_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="RECORDED")
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
