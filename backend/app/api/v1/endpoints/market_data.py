"""PRD 06 Market Data REST API endpoints: quotes, candle history, timeframes, status, and chart preferences."""

from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import ValidationException
from app.integrations.market_data.candle_aggregator import (
    TIMEFRAME_CATALOG,
    TIMEFRAME_SECONDS,
)
from app.models.chart_analysis import UserChartPreference
from app.models.user import User
from app.repositories.market_repository import MarketRepository
from app.schemas.market import MarketFeedStatusSummary
from app.schemas.market_data import (
    CandleListResponse,
    ChartPreferenceOut,
    ChartPreferenceUpdateRequest,
    QuoteOut,
    TimeframeOptionOut,
)
from app.services.assets.asset_service import AssetService
from app.services.market_data.market_data_service import MarketDataService
from app.utils.sanitization import sanitize_search_query

router = APIRouter(prefix="/market-data", tags=["Market Data"])


def _get_or_create_preferences(db: Session, user_id: int) -> UserChartPreference:
    pref = db.scalar(
        select(UserChartPreference).where(UserChartPreference.user_id == user_id)
    )
    if pref is None:
        pref = UserChartPreference(user_id=user_id)
        db.add(pref)
        db.commit()
        db.refresh(pref)
    return pref


def _to_preference_out(pref: UserChartPreference) -> ChartPreferenceOut:
    chart_type = (
        pref.chart_type
        if pref.chart_type in {"candlestick", "line", "area", "bar", "heikin_ashi"}
        else "candlestick"
    )
    selected_market_type = (
        "OTC"
        if pref.selected_market_type == "OTC"
        else ("LIVE" if pref.selected_market_type == "LIVE" else None)
    )
    return ChartPreferenceOut(
        selected_asset_id=pref.selected_asset_id,
        selected_market_type=selected_market_type,  # type: ignore[arg-type]
        chart_type=chart_type,  # type: ignore[arg-type]
        timeframe=pref.timeframe,
        display_timezone=pref.display_timezone,
        show_grid=pref.show_grid,
        show_crosshair=pref.show_crosshair,
        show_price_scale=pref.show_price_scale,
        show_time_scale=pref.show_time_scale,
        show_last_price_line=pref.show_last_price_line,
        up_color=pref.up_color,
        down_color=pref.down_color,
        background_color=pref.background_color,
    )


@router.get("/quote/{asset_id}", response_model=QuoteOut)
async def get_latest_quote(
    asset_id: int,
    market_type: str | None = Query(default=None, description="Enforce LIVE or OTC"),
    db: Session = Depends(get_db),
) -> QuoteOut:
    """Return latest validated quote for an instrument."""
    return await MarketDataService(db).get_latest_quote(
        asset_id,
        market_type=sanitize_search_query(market_type, max_length=16),
    )


@router.get("/history/{asset_id}", response_model=CandleListResponse)
async def get_candle_history(
    asset_id: int,
    market_type: str | None = Query(default=None, description="Enforce LIVE or OTC"),
    timeframe: str = Query(default="1m"),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    limit: int = Query(default=150, ge=1, le=500),
    db: Session = Depends(get_db),
) -> CandleListResponse:
    """Retrieve bounded UTC historical candles for chart rendering."""
    return await MarketDataService(db).get_historical_candles(
        asset_id,
        timeframe=timeframe,
        from_ts=start_time,
        to_ts=end_time,
        limit=limit,
        market_type=sanitize_search_query(market_type, max_length=16),
    )


@router.get("/candles/{asset_id}", response_model=CandleListResponse)
async def get_candles_alias(
    asset_id: int,
    market_type: str | None = Query(default=None, description="Enforce LIVE or OTC"),
    timeframe: str = Query(default="1m"),
    start_time: datetime | None = Query(default=None),
    end_time: datetime | None = Query(default=None),
    limit: int = Query(default=150, ge=1, le=500),
    db: Session = Depends(get_db),
) -> CandleListResponse:
    """Alias for historical candle retrieval per PRD 06 specification."""
    return await MarketDataService(db).get_historical_candles(
        asset_id,
        timeframe=timeframe,
        from_ts=start_time,
        to_ts=end_time,
        limit=limit,
        market_type=sanitize_search_query(market_type, max_length=16),
    )


@router.get("/timeframes", response_model=list[TimeframeOptionOut])
def list_timeframes(
    asset_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
) -> list[TimeframeOptionOut]:
    """List chart intervals and whether each is available for the requested instrument."""
    supported_set: set[str] | None = None
    if asset_id is not None:
        if asset_id <= 0:
            raise ValidationException("asset_id must be a positive integer.")
        asset = MarketRepository(db).get_asset_by_id(asset_id)
        if asset is not None:
            supported_set = set(asset.supported_timeframes or [])

    options: list[TimeframeOptionOut] = []
    for item in TIMEFRAME_CATALOG:
        tf_id = str(item["id"])
        subminute = bool(item["requires_subminute_feed"])
        if supported_set is not None:
            available = tf_id in supported_set
        else:
            available = not subminute
        options.append(
            TimeframeOptionOut(
                id=tf_id,
                label=str(item["label"]),
                seconds=int(item["seconds"]),  # type: ignore[arg-type]
                requires_subminute_feed=subminute,
                available=available,
            )
        )
    return options


@router.get("/status", response_model=MarketFeedStatusSummary)
def get_market_data_status(db: Session = Depends(get_db)) -> MarketFeedStatusSummary:
    """Return provider health and LIVE/OTC connection summary."""
    return AssetService(MarketRepository(db)).get_market_status()


@router.get("/preferences", response_model=ChartPreferenceOut)
def get_chart_preferences(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartPreferenceOut:
    """Retrieve persisted chart appearance and layout preferences for the user."""
    pref = _get_or_create_preferences(db, current_user.id)
    return _to_preference_out(pref)


@router.put("/preferences", response_model=ChartPreferenceOut)
def update_chart_preferences(
    payload: ChartPreferenceUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartPreferenceOut:
    """Persist user chart appearance, timezone, asset, and timeframe preferences."""
    if payload.timeframe is not None and payload.timeframe not in TIMEFRAME_SECONDS:
        raise ValidationException(f"Unsupported timeframe '{payload.timeframe}'.")

    pref = _get_or_create_preferences(db, current_user.id)
    updates = payload.model_dump(exclude_unset=True)
    for field, value in updates.items():
        setattr(pref, field, value)
    db.commit()
    db.refresh(pref)
    return _to_preference_out(pref)
