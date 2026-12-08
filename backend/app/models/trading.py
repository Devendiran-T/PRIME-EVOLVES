"""Trading engine ORM models: trades, snapshots, contract configs, events, demo ledger, and settlement jobs."""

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


class Trade(Base, TimestampMixin):
    """Fixed-expiry simulated or future authorized trade contract."""

    __tablename__ = "trades"
    __table_args__ = (
        UniqueConstraint(
            "account_id", "idempotency_key", name="uq_trades_account_idempotency"
        ),
        Index("ix_trades_user_status", "user_id", "status"),
        Index("ix_trades_account_status", "account_id", "status"),
        Index("ix_trades_expiry_status", "expiry_timestamp", "status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    public_trade_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False
    )
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    provider_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("market_providers.id", ondelete="RESTRICT"), nullable=False
    )
    account_type: Mapped[str] = mapped_column(String(16), nullable=False)
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False)
    payout_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    capital_percentage: Mapped[Decimal | None] = mapped_column(
        Numeric(7, 4), nullable=True
    )
    potential_profit: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 8), nullable=True
    )
    expected_return: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 8), nullable=True
    )
    entry_price: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    entry_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expiry_duration: Mapped[int] = mapped_column(Integer, nullable=False)
    expiry_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    settlement_price: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 10), nullable=True
    )
    settlement_timestamp: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    profit_loss: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 8), nullable=True
    )
    total_return: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 8), nullable=True
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="OPEN")
    result: Mapped[str | None] = mapped_column(String(16), nullable=True)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)

    snapshots: Mapped[list["TradePriceSnapshot"]] = relationship(back_populates="trade")
    events: Mapped[list["TradeEvent"]] = relationship(back_populates="trade")


class TradePriceSnapshot(Base, TimestampMixin):
    """Auditable entry and settlement price snapshots."""

    __tablename__ = "trade_price_snapshots"
    __table_args__ = (
        Index("ix_trade_snapshots_trade", "trade_id", "snapshot_type"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    trade_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("trades.id", ondelete="RESTRICT"), nullable=False
    )
    snapshot_type: Mapped[str] = mapped_column(String(16), nullable=False)
    provider_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("market_providers.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    provider_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    trade: Mapped["Trade"] = relationship(back_populates="snapshots")


class TradeContractConfig(Base, TimestampMixin):
    """Per-asset, market-type, and expiry contract rules."""

    __tablename__ = "trade_contract_configs"
    __table_args__ = (
        UniqueConstraint(
            "asset_id",
            "market_type",
            "account_type",
            "expiry_duration",
            name="uq_contract_config",
        ),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    account_type: Mapped[str] = mapped_column(String(16), nullable=False, default="DEMO")
    expiry_duration: Mapped[int] = mapped_column(Integer, nullable=False)
    payout_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    minimum_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("1.00000000")
    )
    maximum_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("1000.00000000")
    )
    draw_policy: Mapped[str] = mapped_column(
        String(32), nullable=False, default="REFUND_STAKE"
    )
    enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class TradeEvent(Base, TimestampMixin):
    """Immutable trade lifecycle state-transition log."""

    __tablename__ = "trade_events"
    __table_args__ = (
        Index("ix_trade_events_trade_created", "trade_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    trade_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("trades.id", ondelete="RESTRICT"), nullable=False
    )
    event_type: Mapped[str] = mapped_column(String(64), nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    event_payload: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    trade: Mapped["Trade"] = relationship(back_populates="events")


class DemoLedger(Base, TimestampMixin):
    """Immutable virtual ledger for DEMO account balance mutations."""

    __tablename__ = "demo_ledger"
    __table_args__ = (
        Index("ix_demo_ledger_account_created", "account_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False
    )
    trade_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("trades.id", ondelete="RESTRICT"), nullable=True
    )
    transaction_type: Mapped[str] = mapped_column(String(32), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    balance_before: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    balance_after: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(
        String(128), unique=True, nullable=False
    )


class SettlementJob(Base, TimestampMixin):
    """Persistent expiry settlement queue job recoverable across restarts."""

    __tablename__ = "settlement_jobs"
    __table_args__ = (
        Index("ix_settlement_jobs_status_sched", "status", "scheduled_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    trade_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("trades.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    scheduled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="PENDING")
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    last_error: Mapped[str | None] = mapped_column(String(512), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class DemoOrderRequest(Base, TimestampMixin):
    """Audited validated demo order configuration & handoff record (PRD 08 -> PRD 09)."""

    __tablename__ = "demo_order_requests"
    __table_args__ = (
        UniqueConstraint(
            "account_id",
            "idempotency_key",
            name="uq_demo_order_req_account_idempotency",
        ),
        Index("ix_demo_order_requests_user", "user_id", "created_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    account_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("accounts.id", ondelete="RESTRICT"), nullable=False
    )
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_mode: Mapped[str] = mapped_column(String(16), nullable=False)
    direction: Mapped[str] = mapped_column(String(8), nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    expiry_seconds: Mapped[int] = mapped_column(Integer, nullable=False)
    reference_price: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    payout_percentage: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    potential_profit: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    potential_return: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    idempotency_key: Mapped[str] = mapped_column(String(128), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="HANDED_OFF")
    trade_id: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("trades.id", ondelete="RESTRICT"), nullable=True
    )
