"""Trading account and account settings ORM models."""

from decimal import Decimal
from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Index, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class Account(Base, TimestampMixin):
    """Separated DEMO and REAL trading account ledger boundary."""

    __tablename__ = "accounts"
    __table_args__ = (
        Index("ix_accounts_user_type", "user_id", "account_type"),
        Index("ix_accounts_status", "status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    account_number: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    account_type: Mapped[str] = mapped_column(String(16), nullable=False, default="DEMO")
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    balance: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("0.00000000")
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    # REAL accounts remain disabled until jurisdiction-specific authorization is granted.
    real_trading_enabled: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )

    user: Mapped["User"] = relationship(back_populates="accounts")  # type: ignore[name-defined]
    settings: Mapped["AccountSettings | None"] = relationship(
        back_populates="account", uselist=False
    )


class AccountSettings(Base, TimestampMixin):
    """Per-account trading preferences and risk boundaries."""

    __tablename__ = "account_settings"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    account_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("accounts.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    default_trade_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("10.00000000")
    )
    default_timeframe: Mapped[str] = mapped_column(String(16), nullable=False, default="1m")
    max_daily_loss: Mapped[Decimal | None] = mapped_column(
        Numeric(18, 8), nullable=True
    )
    sound_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    one_click_trading: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    settings_json: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    account: Mapped["Account"] = relationship(back_populates="settings")
