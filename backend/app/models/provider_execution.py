"""PRD 10 provider health logs, sandbox/paper order requests, and execution events."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class ProviderHealthLog(Base):
    """Historical health check telemetry for market-data and execution providers."""

    __tablename__ = "provider_health_logs"
    __table_args__ = (
        Index("ix_provider_health_logs_provider_ts", "provider_id", "checked_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("market_providers.id", ondelete="RESTRICT"), nullable=False
    )
    service_type: Mapped[str] = mapped_column(String(32), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False)
    latency_ms: Mapped[int | None] = mapped_column(Integer, nullable=True)
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    message: Mapped[str | None] = mapped_column(String(512), nullable=True)
    checked_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)


class ProviderOrderRequest(Base, TimestampMixin):
    """Sandbox and paper-trading order routing records (never real-money execution)."""

    __tablename__ = "provider_order_requests"
    __table_args__ = (
        UniqueConstraint(
            "user_id", "idempotency_key", name="uq_provider_order_user_idem"
        ),
        Index("ix_provider_order_requests_user", "user_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    provider_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("market_providers.id", ondelete="RESTRICT"), nullable=False
    )
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    environment: Mapped[str] = mapped_column(String(16), nullable=False, default="PAPER")
    market_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    order_type: Mapped[str] = mapped_column(String(32), nullable=False, default="MARKET")
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    expiry_seconds: Mapped[int | None] = mapped_column(Integer, nullable=True)
    order_payload: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    provider_order_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="CREATED")
    error_code: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(512), nullable=True)

    events: Mapped[list["ProviderExecutionEvent"]] = relationship(
        back_populates="order_request"
    )


class ProviderExecutionEvent(Base):
    """Immutable lifecycle transition events for sandbox/paper provider orders."""

    __tablename__ = "provider_execution_events"
    __table_args__ = (
        Index("ix_provider_exec_events_order", "order_request_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    order_request_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("provider_order_requests.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_event_id: Mapped[str | None] = mapped_column(String(128), nullable=True)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    event_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    event_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    order_request: Mapped["ProviderOrderRequest"] = relationship(
        back_populates="events"
    )
