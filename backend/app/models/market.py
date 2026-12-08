"""Market catalog, provider mapping, sessions, and user favorite asset models."""

from datetime import datetime, time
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
    Time,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class AssetCategory(Base, TimestampMixin):
    """Dynamic market asset category (Forex, Crypto, Commodities, Stocks, Indices)."""

    __tablename__ = "asset_categories"
    __table_args__ = (
        Index("ix_asset_categories_status", "status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(String(255), nullable=True)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")

    assets: Mapped[list["Asset"]] = relationship(back_populates="category")


class MarketProvider(Base, TimestampMixin):
    """External market data provider configuration (no secret credentials stored)."""

    __tablename__ = "market_providers"
    __table_args__ = (
        Index("ix_market_providers_status", "status"),
        Index("ix_market_providers_market_type", "market_type"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    code: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    category_scope: Mapped[str] = mapped_column(String(64), nullable=False)
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DISCONNECTED")
    priority: Mapped[int] = mapped_column(Integer, nullable=False, default=100)
    heartbeat_interval_sec: Mapped[int] = mapped_column(Integer, nullable=False, default=15)
    rate_limit_per_min: Mapped[int] = mapped_column(Integer, nullable=False, default=60)
    timeout_ms: Mapped[int] = mapped_column(Integer, nullable=False, default=5000)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    last_heartbeat_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_error: Mapped[str | None] = mapped_column(String(512), nullable=True)
    provider_type: Mapped[str] = mapped_column(String(32), nullable=False, default="API")
    configuration_reference: Mapped[str | None] = mapped_column(String(120), nullable=True)
    environment: Mapped[str] = mapped_column(String(16), nullable=False, default="SANDBOX")
    api_base_url: Mapped[str | None] = mapped_column(String(255), nullable=True)
    ws_endpoint: Mapped[str | None] = mapped_column(String(255), nullable=True)
    auth_type: Mapped[str] = mapped_column(String(32), nullable=False, default="API_KEY")
    execution_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    provider_assets: Mapped[list["ProviderAsset"]] = relationship(back_populates="provider")


class Asset(Base, TimestampMixin):
    """Dynamic tradeable or watchable instrument with LIVE/OTC classification."""

    __tablename__ = "assets"
    __table_args__ = (
        Index("ix_assets_category_market", "category_id", "market_type"),
        Index("ix_assets_status_active", "status", "is_active"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    display_name: Mapped[str] = mapped_column(String(120), nullable=False)
    category_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("asset_categories.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    base_currency: Mapped[str | None] = mapped_column(String(16), nullable=True)
    quote_currency: Mapped[str | None] = mapped_column(String(16), nullable=True)
    exchange: Mapped[str | None] = mapped_column(String(64), nullable=True)
    instrument_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    price_unit: Mapped[str | None] = mapped_column(String(32), nullable=True)
    price_precision: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    min_price_increment: Mapped[Decimal] = mapped_column(
        Numeric(18, 10), nullable=False, default=Decimal("0.0000100000")
    )
    is_tradable: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="UNAVAILABLE")
    supported_timeframes: Mapped[list[str]] = mapped_column(
        JSON, nullable=False, default=list
    )
    supported_expiry_options: Mapped[list[int]] = mapped_column(
        JSON, nullable=False, default=list
    )
    min_trade_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("1.00000000")
    )
    max_trade_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=Decimal("1000.00000000")
    )
    payout_percentage: Mapped[Decimal | None] = mapped_column(
        Numeric(5, 2), nullable=True
    )
    last_data_update_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    category: Mapped["AssetCategory"] = relationship(back_populates="assets")
    provider_mappings: Mapped[list["ProviderAsset"]] = relationship(back_populates="asset")
    sessions: Mapped[list["MarketSession"]] = relationship(back_populates="asset")


class ProviderAsset(Base, TimestampMixin):
    """Mapping between internal Asset and external MarketProvider symbol."""

    __tablename__ = "provider_assets"
    __table_args__ = (
        UniqueConstraint("provider_id", "asset_id", name="uq_provider_assets_pair"),
        Index("ix_provider_assets_provider_symbol", "provider_id", "provider_symbol"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("market_providers.id", ondelete="RESTRICT"), nullable=False
    )
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    provider_symbol: Mapped[str] = mapped_column(String(120), nullable=False)
    exchange: Mapped[str | None] = mapped_column(String(64), nullable=True)
    price_precision: Mapped[int] = mapped_column(Integer, nullable=False, default=5)
    is_primary: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")
    last_quote_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    provider: Mapped["MarketProvider"] = relationship(back_populates="provider_assets")
    asset: Mapped["Asset"] = relationship(back_populates="provider_mappings")


class MarketSession(Base, TimestampMixin):
    """Trading session hours in UTC for each instrument."""

    __tablename__ = "market_sessions"
    __table_args__ = (
        Index("ix_market_sessions_asset_day", "asset_id", "day_of_week"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    day_of_week: Mapped[int] = mapped_column(Integer, nullable=False)
    open_time_utc: Mapped[time] = mapped_column(Time, nullable=False)
    close_time_utc: Mapped[time] = mapped_column(Time, nullable=False)
    is_24_7: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="ACTIVE")

    asset: Mapped["Asset"] = relationship(back_populates="sessions")


class UserFavoriteAsset(Base, TimestampMixin):
    """Per-user favorited instruments with market type isolation and display ordering."""

    __tablename__ = "user_favorite_assets"
    __table_args__ = (
        UniqueConstraint("user_id", "asset_id", name="uq_user_favorite_asset"),
        Index("ix_user_favorite_assets_user_market", "user_id", "market_type"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False, default="LIVE")
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    asset: Mapped["Asset"] = relationship()


class MarketQuote(Base, TimestampMixin):
    """Latest validated market quotes separated by asset, market_type, and provider."""

    __tablename__ = "market_quotes"
    __table_args__ = (
        Index("ix_market_quotes_asset_type_ts", "asset_id", "market_type", "provider_timestamp"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    provider_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("market_providers.id", ondelete="RESTRICT"), nullable=False
    )
    price: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    bid: Mapped[Decimal | None] = mapped_column(Numeric(18, 10), nullable=True)
    ask: Mapped[Decimal | None] = mapped_column(Numeric(18, 10), nullable=True)
    provider_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    received_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class MarketCandle(Base, TimestampMixin):
    """Validated OHLCV historical candles with strict market_type & provider isolation."""

    __tablename__ = "market_candles"
    __table_args__ = (
        UniqueConstraint(
            "asset_id",
            "market_type",
            "provider_id",
            "timeframe",
            "candle_timestamp",
            name="uq_market_candles_unique",
        ),
        Index(
            "ix_market_candles_lookup",
            "asset_id",
            "market_type",
            "timeframe",
            "candle_timestamp",
        ),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    provider_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("market_providers.id", ondelete="RESTRICT"), nullable=False
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(18, 10), nullable=False)
    volume: Mapped[Decimal | None] = mapped_column(Numeric(24, 8), nullable=True)
    candle_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ProviderStatusRecord(Base, TimestampMixin):
    """Persisted provider connection and health tracking."""

    __tablename__ = "provider_status"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    provider_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("market_providers.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="DISCONNECTED")
    last_connected_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_update_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    error_message: Mapped[str | None] = mapped_column(String(512), nullable=True)
