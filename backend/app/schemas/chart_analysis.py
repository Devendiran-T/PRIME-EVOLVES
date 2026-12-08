"""Schemas for technical indicators, chart drawings, and chart templates."""

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field


class IndicatorCatalogItem(BaseModel):
    """Metadata and default parameters for a supported technical indicator."""

    id: str
    name: str
    short_name: str
    category: str
    placement: Literal["overlay", "pane"]
    requires_volume: bool = False
    description: str
    default_settings: dict[str, Any]


class IndicatorConfigCreate(BaseModel):
    asset_id: int = Field(gt=0)
    market_type: Literal["LIVE", "OTC"]
    timeframe: str = Field(min_length=1, max_length=16)
    indicator_name: str = Field(min_length=1, max_length=64)
    configuration_json: dict[str, Any]
    visibility: bool = True


class IndicatorConfigUpdate(BaseModel):
    configuration_json: dict[str, Any] | None = None
    visibility: bool | None = None


class IndicatorConfigOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    asset_id: int
    market_type: str
    timeframe: str
    indicator_name: str
    configuration_json: dict[str, Any]
    visibility: bool
    created_at: datetime
    updated_at: datetime


class ChartDrawingCreate(BaseModel):
    asset_id: int = Field(gt=0)
    market_type: Literal["LIVE", "OTC"]
    timeframe: str = Field(min_length=1, max_length=16)
    drawing_type: str = Field(min_length=1, max_length=64)
    drawing_data_json: dict[str, Any]


class ChartDrawingUpdate(BaseModel):
    drawing_data_json: dict[str, Any]


class ChartDrawingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    asset_id: int
    market_type: str
    timeframe: str
    drawing_type: str
    drawing_data_json: dict[str, Any]
    created_at: datetime
    updated_at: datetime


class ChartTemplateCreate(BaseModel):
    template_name: str = Field(min_length=1, max_length=120)
    configuration_json: dict[str, Any]
    is_default: bool = False


class ChartTemplateUpdate(BaseModel):
    template_name: str | None = Field(default=None, min_length=1, max_length=120)
    configuration_json: dict[str, Any] | None = None
    is_default: bool | None = None


class ChartTemplateOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    template_name: str
    configuration_json: dict[str, Any]
    is_default: bool
    created_at: datetime
    updated_at: datetime


class ApplyTemplateRequest(BaseModel):
    asset_id: int = Field(gt=0)
    market_type: Literal["LIVE", "OTC"]
    timeframe: str = Field(min_length=1, max_length=16)


class ChartLayoutCreate(BaseModel):
    layout_name: str = Field(min_length=1, max_length=120)
    asset_id: int = Field(gt=0)
    market_type: Literal["LIVE", "OTC"]
    timeframe: str = Field(min_length=1, max_length=16)
    layout_config_json: dict[str, Any]
    is_default: bool = False


class ChartLayoutUpdate(BaseModel):
    layout_name: str | None = Field(default=None, min_length=1, max_length=120)
    timeframe: str | None = Field(default=None, min_length=1, max_length=16)
    layout_config_json: dict[str, Any] | None = None
    is_default: bool | None = None


class ChartLayoutOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    layout_name: str
    asset_id: int
    market_type: str
    timeframe: str
    layout_config_json: dict[str, Any]
    is_default: bool
    created_at: datetime
    updated_at: datetime
