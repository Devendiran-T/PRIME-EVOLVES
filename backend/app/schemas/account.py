"""Account foundation and user account management schemas."""

from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class AccountTypeOut(BaseModel):
    """Supported account type metadata."""

    account_type: str
    display_name: str
    enabled: bool
    description: str
    requires_legal_authorization: bool


class AccountOut(BaseModel):
    """User trading account representation."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    account_number: str
    account_type: Literal["DEMO", "REAL"]
    currency: str
    balance: Decimal
    status: str
    is_active: bool
    is_default: bool
    real_trading_enabled: bool
    created_at: datetime


class CreateDemoAccountRequest(BaseModel):
    currency: str = Field(default="USD", min_length=3, max_length=8)


class SwitchAccountRequest(BaseModel):
    account_mode: Literal["DEMO", "REAL"]
    account_id: int | None = None
