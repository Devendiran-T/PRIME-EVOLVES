"""PRD 15 History export job tracking ORM model."""

from datetime import datetime
from typing import Any

from sqlalchemy import JSON, DateTime, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, PKType, TimestampMixin


class HistoryExportJob(Base, TimestampMixin):
    """Server-side history export job record with ownership and expiry."""

    __tablename__ = "history_export_jobs"
    __table_args__ = (
        Index("ix_history_export_jobs_user_created", "user_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    job_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    export_type: Mapped[str] = mapped_column(String(32), nullable=False)
    file_format: Mapped[str] = mapped_column(String(16), nullable=False)
    filter_configuration: Mapped[dict[str, Any]] = mapped_column(
        JSON, nullable=False, default=dict
    )
    job_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="READY"
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
