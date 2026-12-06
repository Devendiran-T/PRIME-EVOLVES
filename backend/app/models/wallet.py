"""Demo wallet, immutable wallet transaction ledger, adjustments, and reset history ORM models."""

from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    ForeignKey,
    Index,
    Numeric,
    String,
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
