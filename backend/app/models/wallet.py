"""Demo wallet, immutable wallet transaction ledger, adjustments, and reset history ORM models."""

from decimal import Decimal
from datetime import datetime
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


class DemoWallet(Base, TimestampMixin):
    """Virtual DEMO wallet linked 1:1 with a user's DEMO trading account."""

    __tablename__ = "demo_wallets"
    __table_args__ = (
        Index("ix_demo_wallets_user_status", "user_id", "status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    initial_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("0.00000000")
    )
    current_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("0.00000000")
    )
    available_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("0.00000000")
    )
    reserved_balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("0.00000000")
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")

    transactions: Mapped[list["DemoWalletTransaction"]] = relationship(
        back_populates="wallet"
    )
    adjustments: Mapped[list["DemoWalletAdjustment"]] = relationship(
        back_populates="wallet"
    )
    reset_history: Mapped[list["DemoWalletResetHistory"]] = relationship(
        back_populates="wallet"
    )


class DemoWalletTransaction(Base, TimestampMixin):
    """Immutable DEMO wallet transaction ledger entry."""

    __tablename__ = "demo_wallet_transactions"
    __table_args__ = (
        Index("ix_wallet_tx_wallet_created", "wallet_id", "created_at"),
        Index("ix_wallet_tx_type_status", "transaction_type", "status"),
        Index("ix_wallet_tx_trade", "related_trade_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    wallet_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("demo_wallets.id", ondelete="RESTRICT"), nullable=False
    )
    transaction_reference: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )
    transaction_type: Mapped[str] = mapped_column(String(48), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    previous_balance: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    new_balance: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="COMPLETED")
    related_trade_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("trades.id", ondelete="RESTRICT"), nullable=True
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    metadata_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    idempotency_key: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False
    )

    wallet: Mapped["DemoWallet"] = relationship(back_populates="transactions")


class DemoWalletAdjustment(Base, TimestampMixin):
    """Audited administrative virtual demo balance adjustment record."""

    __tablename__ = "demo_wallet_adjustments"
    __table_args__ = (
        Index("ix_wallet_adj_wallet_created", "wallet_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    wallet_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("demo_wallets.id", ondelete="RESTRICT"), nullable=False
    )
    adjustment_reference: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )
    adjustment_type: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)
    performed_by: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )

    wallet: Mapped["DemoWallet"] = relationship(back_populates="adjustments")


class DemoWalletResetHistory(Base, TimestampMixin):
    """Audit log of virtual demo balance resets."""

    __tablename__ = "demo_wallet_reset_history"
    __table_args__ = (
        Index("ix_wallet_reset_wallet_created", "wallet_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    wallet_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("demo_wallets.id", ondelete="RESTRICT"), nullable=False
    )
    previous_balance: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    reset_balance: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    reason: Mapped[str] = mapped_column(String(255), nullable=False)

    wallet: Mapped["DemoWallet"] = relationship(back_populates="reset_history")


class CurrencyConfig(Base, TimestampMixin):
    """Supported currency registry with exact decimal precision rules."""

    __tablename__ = "currency_configs"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(16), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(64), nullable=False)
    symbol: Mapped[str] = mapped_column(String(8), nullable=False)
    decimal_precision: Mapped[int] = mapped_column(Integer, nullable=False, default=2)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class WalletAccount(Base, TimestampMixin):
    """Individual double-entry accounting bucket within a wallet."""

    __tablename__ = "wallet_accounts"
    __table_args__ = (
        UniqueConstraint("wallet_id", "account_code", name="uq_wallet_account_code"),
        Index("ix_wallet_accounts_wallet", "wallet_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    wallet_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("demo_wallets.id", ondelete="RESTRICT"), nullable=False
    )
    account_code: Mapped[str] = mapped_column(String(48), nullable=False)
    account_name: Mapped[str] = mapped_column(String(120), nullable=False)
    account_type: Mapped[str] = mapped_column(String(32), nullable=False)
    normal_balance: Mapped[str] = mapped_column(String(16), nullable=False)
    currency_code: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class LedgerJournal(Base):
    """Immutable balanced double-entry journal header."""

    __tablename__ = "ledger_journals"
    __table_args__ = (
        Index("ix_ledger_journals_wallet_created", "wallet_id", "created_at"),
        Index("ix_ledger_journals_tx_ref", "transaction_reference"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    journal_reference: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    transaction_reference: Mapped[str] = mapped_column(String(64), nullable=False)
    transaction_type: Mapped[str] = mapped_column(String(48), nullable=False)
    wallet_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("demo_wallets.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="POSTED")
    idempotency_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    posted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    entries: Mapped[list["LedgerEntry"]] = relationship(back_populates="journal")


class LedgerEntry(Base):
    """Immutable debit/credit line belonging to a posted LedgerJournal."""

    __tablename__ = "ledger_entries"
    __table_args__ = (
        Index("ix_ledger_entries_journal", "journal_id"),
        Index("ix_ledger_entries_account", "wallet_account_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    journal_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("ledger_journals.id", ondelete="RESTRICT"), nullable=False
    )
    wallet_account_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("wallet_accounts.id", ondelete="RESTRICT"), nullable=False
    )
    debit_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("0.00000000")
    )
    credit_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("0.00000000")
    )
    currency_code: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    journal: Mapped["LedgerJournal"] = relationship(back_populates="entries")
    wallet_account: Mapped["WalletAccount"] = relationship()


class WalletAuditLog(Base):
    """Dedicated wallet and reconciliation audit trail."""

    __tablename__ = "wallet_audit_logs"
    __table_args__ = (
        Index("ix_wallet_audit_logs_wallet_ts", "wallet_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    wallet_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("demo_wallets.id", ondelete="RESTRICT"), nullable=False
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    action: Mapped[str] = mapped_column(String(64), nullable=False)
    old_value_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    new_value_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    performed_by: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
