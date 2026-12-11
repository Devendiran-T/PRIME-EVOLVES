"""Technical indicators catalog, drawing persistence, templates, and saved chart layouts endpoints."""

import html
import json
import re
from typing import Any

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.chart_analysis import (
    UserChartDrawing,
    UserChartLayout,
    UserChartTemplate,
    UserIndicatorSetting,
)
from app.models.user import User
from app.schemas.chart_analysis import (
    ApplyTemplateRequest,
    ChartDrawingCreate,
    ChartDrawingOut,
    ChartDrawingUpdate,
    ChartLayoutCreate,
    ChartLayoutOut,
    ChartLayoutUpdate,
    ChartTemplateCreate,
    ChartTemplateOut,
    ChartTemplateUpdate,
    IndicatorCatalogItem,
    IndicatorConfigCreate,
    IndicatorConfigOut,
    IndicatorConfigUpdate,
)

SUPPORTED_DRAWING_TYPES = {
    "cursor",
    "crosshair",
    "trendline",
    "horizontal_line",
    "vertical_line",
    "ray",
    "extended_line",
    "parallel_channel",
    "price_channel",
    "fib_retracement",
    "fib_extension",
    "rectangle",
    "circle",
    "arrow",
    "text",
    "freehand",
    "price_range",
    "time_range",
    "candle_count",
    "price_pct_diff",
}

_SCRIPT_TAG_RE = re.compile(r"<\s*/?\s*script[^>]*>", re.IGNORECASE)


def _validate_json_size(data: dict[str, Any], max_bytes: int = 32768) -> None:
    if len(json.dumps(data)) > max_bytes:
        raise ValidationException("Configuration JSON payload exceeds maximum allowed size.")


def _sanitize_drawing_payload(drawing_type: str, data: dict[str, Any]) -> dict[str, Any]:
    if drawing_type not in SUPPORTED_DRAWING_TYPES:
        raise ValidationException(f"Unsupported drawing_type '{drawing_type}'.")
    _validate_json_size(data)
    cleaned = dict(data)
    if isinstance(cleaned.get("text"), str):
        raw_text = _SCRIPT_TAG_RE.sub("", cleaned["text"]).strip()
        cleaned["text"] = html.escape(raw_text[:200], quote=True)
    return cleaned

indicators_router = APIRouter(prefix="/indicators", tags=["Indicators"])
chart_router = APIRouter(prefix="/chart", tags=["Chart Analysis"])

INDICATOR_CATALOG: list[IndicatorCatalogItem] = [
    IndicatorCatalogItem(id="sma", name="Simple Moving Average", short_name="SMA", category="Trend", placement="overlay", description="Equal-weighted moving average.", default_settings={"period": 14, "source": "close", "color": "#38bdf8", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="ema", name="Exponential Moving Average", short_name="EMA", category="Trend", placement="overlay", description="Weighted moving average emphasizing recent prices.", default_settings={"period": 20, "source": "close", "color": "#c8ff29", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="wma", name="Weighted Moving Average", short_name="WMA", category="Trend", placement="overlay", description="Linearly weighted moving average.", default_settings={"period": 14, "source": "close", "color": "#a78bfa", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="vwap", name="Volume Weighted Average Price", short_name="VWAP", category="Trend", placement="overlay", requires_volume=True, description="Intraday volume-weighted benchmark.", default_settings={"color": "#f59e0b", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="ichimoku", name="Ichimoku Cloud", short_name="ICHIMOKU", category="Trend", placement="overlay", description="Tenkan, Kijun, and Senkou Span lines.", default_settings={"tenkanPeriod": 9, "kijunPeriod": 26, "senkouBPeriod": 52, "color": "#22d3ee", "lineWidth": 1, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="psar", name="Parabolic SAR", short_name="PSAR", category="Trend", placement="overlay", description="Trailing stop and trend reversal points.", default_settings={"step": 0.02, "maxStep": 0.2, "color": "#f472b6", "lineWidth": 2, "lineStyle": "dotted"}),
    IndicatorCatalogItem(id="rsi", name="Relative Strength Index", short_name="RSI", category="Momentum", placement="pane", description="Momentum oscillator measuring overbought/oversold conditions.", default_settings={"period": 14, "overbought": 70, "oversold": 30, "source": "close", "color": "#c8ff29", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="macd", name="MACD", short_name="MACD", category="Momentum", placement="pane", description="Moving average convergence/divergence.", default_settings={"fastPeriod": 12, "slowPeriod": 26, "signalPeriod": 9, "source": "close", "color": "#38bdf8", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="stochastic", name="Stochastic Oscillator", short_name="STOCH", category="Momentum", placement="pane", description="%K and %D momentum oscillator.", default_settings={"kPeriod": 14, "dPeriod": 3, "smooth": 3, "color": "#a78bfa", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="cci", name="Commodity Channel Index", short_name="CCI", category="Momentum", placement="pane", description="Deviation from statistical mean price.", default_settings={"period": 20, "color": "#fb923c", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="roc", name="Rate of Change", short_name="ROC", category="Momentum", placement="pane", description="Percentage price change over N periods.", default_settings={"period": 12, "source": "close", "color": "#34d399", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="williams_r", name="Williams %R", short_name="%R", category="Momentum", placement="pane", description="Close relative to high-low range.", default_settings={"period": 14, "color": "#f43f5e", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="awesome", name="Awesome Oscillator", short_name="AO", category="Momentum", placement="pane", description="5/34-period HL2 momentum difference.", default_settings={"fastPeriod": 5, "slowPeriod": 34, "color": "#10b981", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="bollinger", name="Bollinger Bands", short_name="BB", category="Volatility", placement="overlay", description="Standard deviation volatility bands.", default_settings={"period": 20, "stdDev": 2, "source": "close", "color": "#60a5fa", "lineWidth": 1, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="atr", name="Average True Range", short_name="ATR", category="Volatility", placement="pane", description="Average true range volatility measure.", default_settings={"period": 14, "color": "#f59e0b", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="keltner", name="Keltner Channels", short_name="KC", category="Volatility", placement="overlay", description="EMA envelope scaled by ATR.", default_settings={"period": 20, "atrPeriod": 10, "multiplier": 2, "color": "#e879f9", "lineWidth": 1, "lineStyle": "dashed"}),
    IndicatorCatalogItem(id="volume", name="Volume", short_name="VOL", category="Volume", placement="pane", requires_volume=True, description="Traded volume per candle (requires provider volume).", default_settings={"color": "#38bdf8", "lineWidth": 1, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="obv", name="On-Balance Volume", short_name="OBV", category="Volume", placement="pane", requires_volume=True, description="Cumulative volume flow (requires provider volume).", default_settings={"color": "#22d3ee", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="mfi", name="Money Flow Index", short_name="MFI", category="Volume", placement="pane", requires_volume=True, description="Volume-weighted RSI (requires provider volume).", default_settings={"period": 14, "color": "#facc15", "lineWidth": 2, "lineStyle": "solid"}),
    IndicatorCatalogItem(id="adx", name="Average Directional Index (+DI/-DI)", short_name="ADX", category="Trend Strength", placement="pane", description="ADX with +DI and -DI trend strength lines.", default_settings={"period": 14, "color": "#c8ff29", "lineWidth": 2, "lineStyle": "solid"}),
]

_CATALOG_MAP = {item.id: item for item in INDICATOR_CATALOG}


@indicators_router.get("", response_model=list[IndicatorCatalogItem])
def list_indicators() -> list[IndicatorCatalogItem]:
    return INDICATOR_CATALOG


@indicators_router.get("/configurations", response_model=list[IndicatorConfigOut])
def list_indicator_configurations(
    asset_id: int = Query(gt=0),
    market_type: str = Query(..., pattern="^(LIVE|OTC)$"),
    timeframe: str = Query(min_length=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[IndicatorConfigOut]:
    stmt = select(UserIndicatorSetting).where(
        UserIndicatorSetting.user_id == current_user.id,
        UserIndicatorSetting.asset_id == asset_id,
        UserIndicatorSetting.market_type == market_type,
        UserIndicatorSetting.timeframe == timeframe,
    )
    return [IndicatorConfigOut.model_validate(r) for r in db.scalars(stmt).all()]


@indicators_router.post(
    "/configurations",
    response_model=IndicatorConfigOut,
    status_code=status.HTTP_201_CREATED,
)
def save_indicator_configuration(
    payload: IndicatorConfigCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IndicatorConfigOut:
    if payload.indicator_name.lower() not in _CATALOG_MAP:
        raise ValidationException(f"Unsupported indicator '{payload.indicator_name}'.")
    _validate_json_size(payload.configuration_json)
    record = UserIndicatorSetting(
        user_id=current_user.id,
        asset_id=payload.asset_id,
        market_type=payload.market_type,
        timeframe=payload.timeframe,
        indicator_name=payload.indicator_name.lower(),
        configuration_json=payload.configuration_json,
        visibility=payload.visibility,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return IndicatorConfigOut.model_validate(record)


@indicators_router.put("/configurations/{config_id}", response_model=IndicatorConfigOut)
def update_indicator_configuration(
    config_id: int,
    payload: IndicatorConfigUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IndicatorConfigOut:
    record = db.get(UserIndicatorSetting, config_id)
    if record is None:
        raise NotFoundException("Indicator configuration not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to modify this indicator configuration.")
    if payload.configuration_json is not None:
        record.configuration_json = payload.configuration_json
    if payload.visibility is not None:
        record.visibility = payload.visibility
    db.commit()
    db.refresh(record)
    return IndicatorConfigOut.model_validate(record)


@indicators_router.delete("/configurations/{config_id}")
def delete_indicator_configuration(
    config_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    record = db.get(UserIndicatorSetting, config_id)
    if record is None:
        raise NotFoundException("Indicator configuration not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to delete this indicator configuration.")
    db.delete(record)
    db.commit()
    return {"deleted": True}


@indicators_router.get("/{indicator_name}/settings", response_model=IndicatorCatalogItem)
def get_indicator_default_settings(indicator_name: str) -> IndicatorCatalogItem:
    item = _CATALOG_MAP.get(indicator_name.lower())
    if item is None:
        raise NotFoundException(f"Indicator '{indicator_name}' not found.")
    return item


@chart_router.get("/drawings", response_model=list[ChartDrawingOut])
def list_chart_drawings(
    asset_id: int = Query(gt=0),
    market_type: str = Query(..., pattern="^(LIVE|OTC)$"),
    timeframe: str = Query(min_length=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChartDrawingOut]:
    """Retrieve user drawings strictly scoped to (user, asset_id, market_type, timeframe)."""
    stmt = (
        select(UserChartDrawing)
        .where(
            UserChartDrawing.user_id == current_user.id,
            UserChartDrawing.asset_id == asset_id,
            UserChartDrawing.market_type == market_type,
            UserChartDrawing.timeframe == timeframe,
        )
        .order_by(UserChartDrawing.id.asc())
    )
    return [ChartDrawingOut.model_validate(r) for r in db.scalars(stmt).all()]


@chart_router.post(
    "/drawings",
    response_model=ChartDrawingOut,
    status_code=status.HTTP_201_CREATED,
)
def create_chart_drawing(
    payload: ChartDrawingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartDrawingOut:
    cleaned_data = _sanitize_drawing_payload(
        payload.drawing_type, payload.drawing_data_json
    )
    record = UserChartDrawing(
        user_id=current_user.id,
        asset_id=payload.asset_id,
        market_type=payload.market_type,
        timeframe=payload.timeframe,
        drawing_type=payload.drawing_type,
        drawing_data_json=cleaned_data,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return ChartDrawingOut.model_validate(record)


@chart_router.put("/drawings/{drawing_id}", response_model=ChartDrawingOut)
def update_chart_drawing(
    drawing_id: int,
    payload: ChartDrawingUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartDrawingOut:
    record = db.get(UserChartDrawing, drawing_id)
    if record is None:
        raise NotFoundException("Drawing not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to modify this drawing.")
    record.drawing_data_json = _sanitize_drawing_payload(
        record.drawing_type, payload.drawing_data_json
    )
    db.commit()
    db.refresh(record)
    return ChartDrawingOut.model_validate(record)


@chart_router.delete("/drawings/{drawing_id}")
def delete_chart_drawing(
    drawing_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    record = db.get(UserChartDrawing, drawing_id)
    if record is None:
        raise NotFoundException("Drawing not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to delete this drawing.")
    db.delete(record)
    db.commit()
    return {"deleted": True}


@chart_router.delete("/drawings")
def clear_chart_drawings(
    asset_id: int = Query(gt=0),
    market_type: str = Query(..., pattern="^(LIVE|OTC)$"),
    timeframe: str = Query(min_length=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    db.execute(
        delete(UserChartDrawing).where(
            UserChartDrawing.user_id == current_user.id,
            UserChartDrawing.asset_id == asset_id,
            UserChartDrawing.market_type == market_type,
            UserChartDrawing.timeframe == timeframe,
        )
    )
    db.commit()
    return {"cleared": True}


@chart_router.get("/templates", response_model=list[ChartTemplateOut])
def list_chart_templates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChartTemplateOut]:
    stmt = select(UserChartTemplate).where(
        UserChartTemplate.user_id == current_user.id
    )
    return [ChartTemplateOut.model_validate(r) for r in db.scalars(stmt).all()]


@chart_router.post(
    "/templates",
    response_model=ChartTemplateOut,
    status_code=status.HTTP_201_CREATED,
)
def create_chart_template(
    payload: ChartTemplateCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartTemplateOut:
    if payload.is_default:
        db.execute(
            update(UserChartTemplate)
            .where(UserChartTemplate.user_id == current_user.id)
            .values(is_default=False)
        )
    record = UserChartTemplate(
        user_id=current_user.id,
        template_name=payload.template_name.strip(),
        configuration_json=payload.configuration_json,
        is_default=payload.is_default,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return ChartTemplateOut.model_validate(record)


@chart_router.put("/templates/{template_id}", response_model=ChartTemplateOut)
def update_chart_template(
    template_id: int,
    payload: ChartTemplateUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartTemplateOut:
    record = db.get(UserChartTemplate, template_id)
    if record is None:
        raise NotFoundException("Template not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to update this template.")
    if payload.is_default:
        db.execute(
            update(UserChartTemplate)
            .where(UserChartTemplate.user_id == current_user.id)
            .values(is_default=False)
        )
    if payload.template_name is not None:
        record.template_name = payload.template_name.strip()
    if payload.configuration_json is not None:
        record.configuration_json = payload.configuration_json
    if payload.is_default is not None:
        record.is_default = payload.is_default
    db.commit()
    db.refresh(record)
    return ChartTemplateOut.model_validate(record)


@chart_router.delete("/templates/{template_id}")
def delete_chart_template(
    template_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    record = db.get(UserChartTemplate, template_id)
    if record is None:
        raise NotFoundException("Template not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to delete this template.")
    db.delete(record)
    db.commit()
    return {"deleted": True}


@chart_router.post("/templates/{template_id}/apply", response_model=list[IndicatorConfigOut])
def apply_chart_template(
    template_id: int,
    payload: ApplyTemplateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[IndicatorConfigOut]:
    template = db.get(UserChartTemplate, template_id)
    if template is None:
        raise NotFoundException("Template not found.")
    if template.user_id != current_user.id:
        raise ForbiddenException("Not authorized to apply this template.")

    # Replace active indicators for target scope; never copy drawings across assets/market types
    db.execute(
        delete(UserIndicatorSetting).where(
            UserIndicatorSetting.user_id == current_user.id,
            UserIndicatorSetting.asset_id == payload.asset_id,
            UserIndicatorSetting.market_type == payload.market_type,
            UserIndicatorSetting.timeframe == payload.timeframe,
        )
    )
    indicators = template.configuration_json.get("indicators", [])
    created: list[UserIndicatorSetting] = []
    for ind in indicators:
        if not isinstance(ind, dict) or not ind.get("indicator_name"):
            continue
        rec = UserIndicatorSetting(
            user_id=current_user.id,
            asset_id=payload.asset_id,
            market_type=payload.market_type,
            timeframe=payload.timeframe,
            indicator_name=str(ind["indicator_name"]),
            configuration_json=dict(ind.get("configuration_json", {})),
            visibility=bool(ind.get("visibility", True)),
        )
        db.add(rec)
        created.append(rec)
    db.commit()
    for rec in created:
        db.refresh(rec)
    return [IndicatorConfigOut.model_validate(r) for r in created]


# ---------------------------------------------------------------------------
# PRD 07 /api/v1/chart/indicators aliases (reusing validated indicator service)
# ---------------------------------------------------------------------------


@chart_router.get("/indicators", response_model=list[IndicatorConfigOut])
def list_chart_indicators(
    asset_id: int = Query(gt=0),
    market_type: str = Query(..., pattern="^(LIVE|OTC)$"),
    timeframe: str = Query(min_length=1),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[IndicatorConfigOut]:
    return list_indicator_configurations(
        asset_id=asset_id,
        market_type=market_type,
        timeframe=timeframe,
        current_user=current_user,
        db=db,
    )


@chart_router.post(
    "/indicators",
    response_model=IndicatorConfigOut,
    status_code=status.HTTP_201_CREATED,
)
def create_chart_indicator(
    payload: IndicatorConfigCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IndicatorConfigOut:
    return save_indicator_configuration(
        payload=payload, current_user=current_user, db=db
    )


@chart_router.put("/indicators/{indicator_id}", response_model=IndicatorConfigOut)
def update_chart_indicator(
    indicator_id: int,
    payload: IndicatorConfigUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> IndicatorConfigOut:
    return update_indicator_configuration(
        config_id=indicator_id, payload=payload, current_user=current_user, db=db
    )


@chart_router.delete("/indicators/{indicator_id}")
def delete_chart_indicator(
    indicator_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    return delete_indicator_configuration(
        config_id=indicator_id, current_user=current_user, db=db
    )


# ---------------------------------------------------------------------------
# PRD 07 Saved Chart Layouts (/api/v1/chart/layouts) with LIVE/OTC isolation
# ---------------------------------------------------------------------------


@chart_router.get("/layouts", response_model=list[ChartLayoutOut])
def list_chart_layouts(
    asset_id: int | None = Query(default=None, gt=0),
    market_type: str | None = Query(default=None, pattern="^(LIVE|OTC)$"),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ChartLayoutOut]:
    stmt = select(UserChartLayout).where(UserChartLayout.user_id == current_user.id)
    if asset_id is not None:
        stmt = stmt.where(UserChartLayout.asset_id == asset_id)
    if market_type is not None:
        stmt = stmt.where(UserChartLayout.market_type == market_type)
    stmt = stmt.order_by(UserChartLayout.updated_at.desc(), UserChartLayout.id.desc())
    return [ChartLayoutOut.model_validate(r) for r in db.scalars(stmt).all()]


@chart_router.post(
    "/layouts",
    response_model=ChartLayoutOut,
    status_code=status.HTTP_201_CREATED,
)
def create_chart_layout(
    payload: ChartLayoutCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartLayoutOut:
    _validate_json_size(payload.layout_config_json, max_bytes=65536)
    if payload.is_default:
        db.execute(
            update(UserChartLayout)
            .where(
                UserChartLayout.user_id == current_user.id,
                UserChartLayout.asset_id == payload.asset_id,
                UserChartLayout.market_type == payload.market_type,
            )
            .values(is_default=False)
        )
    record = UserChartLayout(
        user_id=current_user.id,
        layout_name=html.escape(payload.layout_name.strip(), quote=True),
        asset_id=payload.asset_id,
        market_type=payload.market_type,
        timeframe=payload.timeframe,
        layout_config_json=payload.layout_config_json,
        is_default=payload.is_default,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return ChartLayoutOut.model_validate(record)


@chart_router.get("/layouts/{layout_id}", response_model=ChartLayoutOut)
def get_chart_layout(
    layout_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartLayoutOut:
    record = db.get(UserChartLayout, layout_id)
    if record is None:
        raise NotFoundException("Chart layout not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to access this chart layout.")
    return ChartLayoutOut.model_validate(record)


@chart_router.put("/layouts/{layout_id}", response_model=ChartLayoutOut)
def update_chart_layout(
    layout_id: int,
    payload: ChartLayoutUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartLayoutOut:
    record = db.get(UserChartLayout, layout_id)
    if record is None:
        raise NotFoundException("Chart layout not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to update this chart layout.")
    if payload.layout_config_json is not None:
        _validate_json_size(payload.layout_config_json, max_bytes=65536)
        record.layout_config_json = payload.layout_config_json
    if payload.is_default:
        db.execute(
            update(UserChartLayout)
            .where(
                UserChartLayout.user_id == current_user.id,
                UserChartLayout.asset_id == record.asset_id,
                UserChartLayout.market_type == record.market_type,
            )
            .values(is_default=False)
        )
    if payload.layout_name is not None:
        record.layout_name = html.escape(payload.layout_name.strip(), quote=True)
    if payload.timeframe is not None:
        record.timeframe = payload.timeframe
    if payload.is_default is not None:
        record.is_default = payload.is_default
    db.commit()
    db.refresh(record)
    return ChartLayoutOut.model_validate(record)


@chart_router.post(
    "/layouts/{layout_id}/duplicate",
    response_model=ChartLayoutOut,
    status_code=status.HTTP_201_CREATED,
)
def duplicate_chart_layout(
    layout_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ChartLayoutOut:
    source = db.get(UserChartLayout, layout_id)
    if source is None:
        raise NotFoundException("Chart layout not found.")
    if source.user_id != current_user.id:
        raise ForbiddenException("Not authorized to duplicate this chart layout.")
    copy_rec = UserChartLayout(
        user_id=current_user.id,
        layout_name=f"{source.layout_name} (Copy)"[:120],
        asset_id=source.asset_id,
        market_type=source.market_type,
        timeframe=source.timeframe,
        layout_config_json=dict(source.layout_config_json),
        is_default=False,
    )
    db.add(copy_rec)
    db.commit()
    db.refresh(copy_rec)
    return ChartLayoutOut.model_validate(copy_rec)


@chart_router.delete("/layouts/{layout_id}")
def delete_chart_layout(
    layout_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, bool]:
    record = db.get(UserChartLayout, layout_id)
    if record is None:
        raise NotFoundException("Chart layout not found.")
    if record.user_id != current_user.id:
        raise ForbiddenException("Not authorized to delete this chart layout.")
    db.delete(record)
    db.commit()
    return {"deleted": True}


@chart_router.get("/analysis/{asset_id}")
async def get_chart_market_intelligence(
    asset_id: int,
    market_type: str = Query(..., pattern="^(LIVE|OTC)$"),
    timeframe: str = Query(default="1m", min_length=1),
    limit: int = Query(default=120, ge=20, le=500),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Return deterministic SMC/ICT, trend, volatility, and MTF market intelligence."""
    from app.services.market_data.market_intelligence_service import (
        MarketIntelligenceService,
    )

    return await MarketIntelligenceService(db).analyze_asset(
        asset_id=asset_id,
        market_type=market_type,
        timeframe=timeframe,
        limit=limit,
    )


@chart_router.get("/scanner")
async def scan_market_opportunities(
    timeframe: str = Query(default="1m", min_length=1),
    category: str | None = Query(default=None),
    market_type: str | None = Query(default=None),
    limit_assets: int = Query(default=20, ge=1, le=50),
    _current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    """Scan available LIVE/OTC assets for trend, SMC, ICT, and volatility conditions."""
    from app.services.market_data.market_intelligence_service import MarketScannerService

    return await MarketScannerService(db).scan_markets(
        timeframe=timeframe,
        category=category,
        market_type=market_type,
        limit_assets=limit_assets,
    )
