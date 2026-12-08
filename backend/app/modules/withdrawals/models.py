"""PRD 13 Withdrawal & Payout Management ORM models (Sandbox / Simulation Mode)."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class PayoutMethod(Base, TimestampMixin):
    """Configurable payout channel backed by an authorized payment/payout provider."""

    __tablename__ = "payout_methods"
    __table_args__ = (
        Index("ix_payout_methods_provider_enabled", "provider_id", "is_enabled"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payment_providers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    method_name: Mapped[str] = mapped_column(String(120), nullable=False)
    method_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    category: Mapped[str] = mapped_column(String(32), nullable=False)
    supported_currencies: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    minimum_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("10.00")
    )
    maximum_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("10000.00")
    )
    fee_configuration: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    processing_time: Mapped[str] = mapped_column(
        String(64), nullable=False, default="1–2 mins (Sandbox)"
    )
    verification_required: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    provider = relationship("PaymentProvider")


class PayoutDestination(Base, TimestampMixin):
    """User's saved payout destination with encrypted sensitive payload and masked display."""

    __tablename__ = "payout_destinations"
    __table_args__ = (
        Index("ix_payout_destinations_user_active", "user_id", "is_active"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    method_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payout_methods.id", ondelete="RESTRICT"),
        nullable=False,
    )
    destination_type: Mapped[str] = mapped_column(String(32), nullable=False)
    account_holder_name: Mapped[str] = mapped_column(String(150), nullable=False)
    encrypted_destination_data: Mapped[str] = mapped_column(Text, nullable=False)
    masked_destination: Mapped[str] = mapped_column(String(120), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    country: Mapped[str] = mapped_column(String(64), nullable=False, default="US")
    verification_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="UNVERIFIED"
    )
    verification_reference: Mapped[str | None] = mapped_column(
        String(80), nullable=True
    )
    verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    method: Mapped["PayoutMethod"] = relationship()


class Withdrawal(Base, TimestampMixin):
    """Withdrawal request lifecycle record with reservation & settlement guards."""

    __tablename__ = "withdrawals"
    __table_args__ = (
        Index(
            "ix_withdrawals_user_status_created",
            "user_id",
            "status",
            "created_at",
        ),
        Index("ix_withdrawals_provider_ref", "provider_payout_reference"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    wallet_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    withdrawal_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    idempotency_key: Mapped[str | None] = mapped_column(
        String(64), unique=True, nullable=True
    )
    payout_destination_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payout_destinations.id", ondelete="RESTRICT"),
        nullable=False,
    )
    method_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payout_methods.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payment_providers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_payout_reference: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    fee_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    final_payout_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False
    )
    status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="REQUESTED"
    )
    environment: Mapped[str] = mapped_column(
        String(16), nullable=False, default="SANDBOX"
    )
    reservation_state: Mapped[str] = mapped_column(
        String(24), nullable=False, default="RESERVED"
    )
    review_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    requested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    approved_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    destination: Mapped["PayoutDestination"] = relationship()
    method: Mapped["PayoutMethod"] = relationship()
    provider = relationship("PaymentProvider")
    status_history: Mapped[list["WithdrawalStatusHistory"]] = relationship(
        back_populates="withdrawal", cascade="all, delete-orphan"
    )


class WithdrawalStatusHistory(Base):
    """Immutable audit log of every withdrawal status transition."""

    __tablename__ = "withdrawal_status_history"
    __table_args__ = (
        Index("ix_withdrawal_status_hist_wid", "withdrawal_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    withdrawal_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("withdrawals.id", ondelete="CASCADE"), nullable=False
    )
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    changed_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    withdrawal: Mapped["Withdrawal"] = relationship(back_populates="status_history")


class PayoutProviderEvent(Base):
    """Idempotent audit table for incoming payout provider webhook events."""

    __tablename__ = "payout_provider_events"
    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "provider_event_id",
            name="uq_payout_provider_event_id",
        ),
        Index("ix_payout_events_withdrawal_id", "withdrawal_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payment_providers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_event_id: Mapped[str] = mapped_column(String(120), nullable=False)
    withdrawal_id: Mapped[int | None] = mapped_column(
        PKType,
        ForeignKey("withdrawals.id", ondelete="RESTRICT"),
        nullable=True,
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    signature_verified: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    processing_status: Mapped[str] = mapped_column(String(64), nullable=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class WithdrawalLedgerEntry(Base):
    """Immutable double-entry ledger for withdrawal reservation, finalization, and release."""

    __tablename__ = "withdrawal_ledger_entries"
    __table_args__ = (
        Index("ix_withdrawal_ledger_wid", "withdrawal_id"),
        Index("ix_withdrawal_ledger_wallet", "wallet_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    journal_reference: Mapped[str] = mapped_column(String(48), nullable=False)
    withdrawal_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("withdrawals.id", ondelete="RESTRICT"), nullable=False
    )
    wallet_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    entry_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # RESERVE | FINALIZE | COMPENSATING_RELEASE
    account_code: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_side: Mapped[str] = mapped_column(String(8), nullable=False)  # DEBIT | CREDIT
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
