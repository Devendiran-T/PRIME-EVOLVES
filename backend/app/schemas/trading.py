"""Pydantic schemas for trade execution, configuration, balances, and reconciliation."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class CreateTradeRequest(BaseModel):
    """Fixed-expiry DEMO trade submission payload."""

    account_id: int = Field(gt=0)
    asset_id: int = Field(gt=0)
    market_type: Literal["LIVE", "OTC"]
    direction: Literal["CALL", "PUT"]
    amount: Decimal = Field(gt=Decimal("0"))
    expiry_seconds: int = Field(gt=0)
    idempotency_key: str = Field(min_length=8, max_length=128)


class TradeOut(BaseModel):
    """Standardized trade record."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    public_trade_id: str
    user_id: int
    account_id: int
    asset_id: int
    asset_symbol: str | None = None
    asset_category: str | None = None
    provider_id: int
    account_type: str
    market_type: Literal["LIVE", "OTC"]
    direction: Literal["CALL", "PUT"]
    amount: Decimal
    currency: str
    payout_percentage: Decimal
    entry_price: Decimal
    entry_timestamp: datetime
    expiry_duration: int
    expiry_timestamp: datetime
    settlement_price: Decimal | None = None
    settlement_timestamp: datetime | None = None
    profit_loss: Decimal | None = None
    total_return: Decimal | None = None
    status: str
    result: str | None = None
    created_at: datetime
    updated_at: datetime


class TradeListResponse(BaseModel):
    items: list[TradeOut]
    total: int


class AccountBalanceOut(BaseModel):
    account_id: int
    account_number: str
    account_type: Literal["DEMO", "REAL"]
    currency: str
    balance: Decimal
    real_trading_enabled: bool


class TradingConfigOut(BaseModel):
    demo_trading_enabled: bool
    real_trading_enabled: bool
    supported_expiries: list[int]
    draw_policy: str
    settlement_retry_limit: int


class AssetTradeConfigOut(BaseModel):
    asset_id: int
    symbol: str
    market_type: Literal["LIVE", "OTC"]
    is_tradable: bool
    supported_expiries: list[int]
    payout_percentage: Decimal | None = None
    minimum_amount: Decimal
    maximum_amount: Decimal
    draw_policy: str


class ReconciliationReportOut(BaseModel):
    account_id: int
    account_type: str
    recorded_balance: Decimal
    ledger_calculated_balance: Decimal
    is_balanced: bool
    overdue_open_trades: int
