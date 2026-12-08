"""PRD 12 Deposit & Payment Gateway ORM models (Sandbox / Test Mode)."""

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
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class PaymentProvider(Base, TimestampMixin):
    """Registered payment gateway provider (sandbox or future live)."""

    __tablename__ = "payment_providers"
    __table_args__ = (
        Index("ix_payment_providers_env_enabled", "environment", "is_enabled"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_code: Mapped[str] = mapped_column(String(40), unique=True, nullable=False)
    provider_name: Mapped[str] = mapped_column(String(120), nullable=False)
    environment: Mapped[str] = mapped_column(
        String(16), nullable=False, default="SANDBOX"
    )
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    supports_deposits: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    supports_withdrawals: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    webhook_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=True
    )
    config_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    methods: Mapped[list["PaymentMethod"]] = relationship(
        back_populates="provider", cascade="all, delete-orphan"
    )


class PaymentMethod(Base, TimestampMixin):
    """Supported payment channel exposed in Deposit UI."""

    __tablename__ = "payment_methods"
    __table_args__ = (
        Index("ix_payment_methods_provider_enabled", "provider_id", "is_enabled"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payment_providers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    method_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    method_type: Mapped[str] = mapped_column(String(32), nullable=False)
    supported_currencies: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    min_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("10.00")
    )
    max_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("10000.00")
    )
    fee_type: Mapped[str] = mapped_column(
        String(16), nullable=False, default="PERCENT"
    )
    fee_value: Mapped[Decimal] = mapped_column(
        Numeric(18, 4), nullable=False, default=Decimal("0.0000")
    )
    processing_time_label: Mapped[str] = mapped_column(
        String(64), nullable=False, default="Instant (Sandbox)"
    )
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    provider: Mapped["PaymentProvider"] = relationship(back_populates="methods")


class SandboxFundingWallet(Base, TimestampMixin):
    """Isolated sandbox-only funding wallet (never touches DemoWallet)."""

    __tablename__ = "sandbox_funding_wallets"
    __table_args__ = (
        UniqueConstraint("user_id", "currency", name="uq_sandbox_funding_user_currency"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    wallet_reference: Mapped[str] = mapped_column(
        String(40), unique=True, nullable=False
    )
    environment: Mapped[str] = mapped_column(
        String(16), nullable=False, default="SANDBOX"
    )
    is_production: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    available_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    pending_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    total_deposited: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )


class Deposit(Base, TimestampMixin):
    """Deposit transaction and payment session lifecycle record."""

    __tablename__ = "deposits"
    __table_args__ = (
        Index("ix_deposits_user_status_created", "user_id", "status", "created_at"),
        Index("ix_deposits_provider_tx", "provider_transaction_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    sandbox_wallet_id: Mapped[int | None] = mapped_column(
        PKType,
        ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"),
        nullable=True,
    )
    provider_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payment_providers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    payment_method_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payment_methods.id", ondelete="RESTRICT"),
        nullable=False,
    )
    deposit_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    idempotency_key: Mapped[str | None] = mapped_column(
        String(64), unique=True, nullable=True
    )
    provider_session_id: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    provider_transaction_id: Mapped[str | None] = mapped_column(
        String(120), nullable=True
    )
    requested_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    fee_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    net_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    requested_currency: Mapped[str] = mapped_column(String(16), nullable=False)
    settlement_currency: Mapped[str] = mapped_column(
        String(16), nullable=False, default="USD"
    )
    exchange_rate: Mapped[Decimal] = mapped_column(
        Numeric(18, 6), nullable=False, default=Decimal("1.000000")
    )
    credited_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="CREATED"
    )
    environment: Mapped[str] = mapped_column(
        String(16), nullable=False, default="SANDBOX"
    )
    is_credited: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    checkout_url: Mapped[str | None] = mapped_column(String(500), nullable=True)
    failure_reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    confirmed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    credited_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    provider: Mapped["PaymentProvider"] = relationship()
    payment_method: Mapped["PaymentMethod"] = relationship()
    status_history: Mapped[list["DepositStatusHistory"]] = relationship(
        back_populates="deposit", cascade="all, delete-orphan"
    )


class PaymentWebhookEvent(Base):
    """Idempotent audit store for incoming payment provider webhooks."""

    __tablename__ = "payment_webhook_events"
    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "provider_event_id",
            name="uq_webhook_provider_event_id",
        ),
        Index("ix_webhook_deposit_ref", "deposit_reference"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("payment_providers.id", ondelete="RESTRICT"),
        nullable=False,
    )
    provider_event_id: Mapped[str] = mapped_column(String(120), nullable=False)
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    deposit_reference: Mapped[str | None] = mapped_column(String(48), nullable=True)
    signature_valid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    payload_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    processed: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    processing_result: Mapped[str | None] = mapped_column(String(64), nullable=True)
    error_message: Mapped[str | None] = mapped_column(String(500), nullable=True)
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    processed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class DepositStatusHistory(Base):
    """Immutable status transition log for every deposit."""

    __tablename__ = "deposit_status_history"
    __table_args__ = (
        Index("ix_deposit_status_hist_deposit_id", "deposit_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    deposit_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("deposits.id", ondelete="CASCADE"), nullable=False
    )
    previous_status: Mapped[str | None] = mapped_column(String(24), nullable=True)
    new_status: Mapped[str] = mapped_column(String(24), nullable=False)
    source: Mapped[str] = mapped_column(String(40), nullable=False)
    notes: Mapped[str | None] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    deposit: Mapped["Deposit"] = relationship(back_populates="status_history")


class DepositLedgerEntry(Base):
    """Balanced double-entry record for verified sandbox deposit credits (separate from DemoWallet)."""

    __tablename__ = "deposit_ledger_entries"
    __table_args__ = (
        Index("ix_deposit_ledger_deposit_id", "deposit_id"),
        Index("ix_deposit_ledger_wallet_id", "sandbox_wallet_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    journal_reference: Mapped[str] = mapped_column(String(48), nullable=False)
    deposit_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("deposits.id", ondelete="RESTRICT"), nullable=False
    )
    sandbox_wallet_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"),
        nullable=False,
    )
    account_code: Mapped[str] = mapped_column(String(64), nullable=False)
    entry_side: Mapped[str] = mapped_column(String(8), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
