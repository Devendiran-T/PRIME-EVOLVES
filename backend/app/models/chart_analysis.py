"""Chart preferences, indicator configurations, drawings, and template models."""

from typing import Any

from sqlalchemy import JSON, Boolean, ForeignKey, Index, String
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, PKType, TimestampMixin


class UserChartPreference(Base, TimestampMixin):
    """Per-user default chart display preferences."""

    __tablename__ = "user_chart_preferences"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), unique=True, nullable=False
    )
    selected_asset_id: Mapped[int | None] = mapped_column(PKType, nullable=True)
    selected_market_type: Mapped[str | None] = mapped_column(String(16), nullable=True)
    chart_type: Mapped[str] = mapped_column(
        String(32), nullable=False, default="candlestick"
    )
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False, default="1m")
    display_timezone: Mapped[str] = mapped_column(String(64), nullable=False, default="UTC")
    show_grid: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_crosshair: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_price_scale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_time_scale: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    show_last_price_line: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    up_color: Mapped[str] = mapped_column(String(24), nullable=False, default="#20C997")
    down_color: Mapped[str] = mapped_column(String(24), nullable=False, default="#F05D5E")
    background_color: Mapped[str] = mapped_column(String(24), nullable=False, default="#050505")


class UserIndicatorSetting(Base, TimestampMixin):
    """Persisted indicator configuration scoped by user, asset, market_type, and timeframe."""

    __tablename__ = "user_indicator_settings"
    __table_args__ = (
        Index(
            "ix_user_indicators_scope",
            "user_id",
            "asset_id",
            "market_type",
            "timeframe",
        ),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    indicator_name: Mapped[str] = mapped_column(String(64), nullable=False)
    configuration_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    visibility: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class UserChartDrawing(Base, TimestampMixin):
    """Persisted chart drawings strictly isolated by user, asset, market_type, and timeframe."""

    __tablename__ = "user_chart_drawings"
    __table_args__ = (
        Index(
            "ix_user_drawings_scope",
            "user_id",
            "asset_id",
            "market_type",
            "timeframe",
        ),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    drawing_type: Mapped[str] = mapped_column(String(64), nullable=False)
    drawing_data_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)


class UserChartTemplate(Base, TimestampMixin):
    """Reusable chart template containing indicator configs and chart display settings."""

    __tablename__ = "user_chart_templates"
    __table_args__ = (
        Index("ix_user_templates_user", "user_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    template_name: Mapped[str] = mapped_column(String(120), nullable=False)
    configuration_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class UserChartLayout(Base, TimestampMixin):
    """Saved chart workspace layout preserving indicators, drawings, and display settings."""

    __tablename__ = "user_chart_layouts"
    __table_args__ = (
        Index("ix_user_layouts_scope", "user_id", "asset_id", "market_type"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    layout_name: Mapped[str] = mapped_column(String(120), nullable=False)
    asset_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False
    )
    market_type: Mapped[str] = mapped_column(String(16), nullable=False)
    timeframe: Mapped[str] = mapped_column(String(16), nullable=False)
    layout_config_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    is_default: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
