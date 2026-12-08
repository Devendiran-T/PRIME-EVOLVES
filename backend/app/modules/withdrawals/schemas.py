"""Pydantic schemas for PRD 13 Withdrawal System & Payout Management."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


class PayoutMethodResponse(BaseModel):
    """Enabled payout method metadata."""

    id: int
    method_code: str
    method_name: str
    category: str
    provider_code: str
    environment: str
    supported_currencies: list[str]
    minimum_amount: Decimal
    maximum_amount: Decimal
    fee_configuration: dict[str, Any]
    processing_time: str
    verification_required: bool
    is_enabled: bool


class WithdrawalOverviewResponse(BaseModel):
    """Eligible sandbox balance, pending reserved amount, limits, and compliance state."""

    environment: str
    production_withdrawals_enabled: bool
    sandbox_payout_enabled: bool
    wallet_reference: str
    currency: str
    available_balance: Decimal
    eligible_balance: Decimal
    pending_withdrawal_amount: Decimal
    demo_balance_isolated: bool = True
    kyc_status: str
    daily_limit: Decimal
    daily_used: Decimal
    daily_remaining: Decimal
    monthly_limit: Decimal
    monthly_used: Decimal
    monthly_remaining: Decimal


class CreatePayoutDestinationRequest(BaseModel):
    """Request payload to register a masked & encrypted payout destination."""

    method_code: str = Field(min_length=2, max_length=48)
    account_holder_name: str = Field(min_length=2, max_length=150)
    currency: str = Field(default="USD", min_length=3, max_length=16)
    country: str = Field(default="US", min_length=2, max_length=64)
    details: dict[str, Any] = Field(default_factory=dict)
    set_as_default: bool = False


class PayoutDestinationResponse(BaseModel):
    """Safe masked representation of a saved payout destination."""

    id: int
    method_id: int
    method_code: str
    method_name: str
    destination_type: str
    account_holder_name: str
    masked_destination: str
    currency: str
    country: str
    verification_status: str
    verification_reference: str | None
    verified_at: datetime | None
    is_default: bool
    is_active: bool
    created_at: datetime


class VerifyDestinationRequest(BaseModel):
    """Optional sandbox simulation trigger for destination ownership check."""

    simulate_fail: bool = False


class CalculateWithdrawalRequest(BaseModel):
    """Fee and payout preview request."""

    method_code: str = Field(min_length=2, max_length=48)
    amount: Decimal = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=16)


class CalculateWithdrawalResponse(BaseModel):
    """Authoritative decimal fee and payout calculation."""

    requested_amount: Decimal
    currency: str
    method_code: str
    method_name: str
    fee_amount: Decimal
    final_payout_amount: Decimal
    processing_time: str
    within_limits: bool
    validation_message: str | None = None


class CreateWithdrawalRequest(BaseModel):
    """Request to submit a withdrawal and atomically reserve eligible funds."""

    method_code: str = Field(min_length=2, max_length=48)
    payout_destination_id: int = Field(gt=0)
    amount: Decimal = Field(gt=0)
    currency: str = Field(default="USD", min_length=3, max_length=16)
    idempotency_key: str | None = Field(default=None, max_length=64)


class WithdrawalStatusHistoryItem(BaseModel):
    """Immutable status transition record."""

    previous_status: str | None
    new_status: str
    reason: str | None
    changed_by: str
    created_at: datetime


class WithdrawalResponse(BaseModel):
    """Withdrawal summary record."""

    id: int
    withdrawal_reference: str
    method_code: str
    method_name: str
    provider_code: str
    environment: str
    payout_destination_id: int
    masked_destination: str
    requested_amount: Decimal
    currency: str
    fee_amount: Decimal
    final_payout_amount: Decimal
    status: str
    reservation_state: str
    provider_payout_reference: str | None
    review_reason: str | None
    failure_reason: str | None
    requested_at: datetime
    approved_at: datetime | None
    completed_at: datetime | None
    created_at: datetime


class WithdrawalDetailResponse(WithdrawalResponse):
    """Detailed withdrawal receipt with status timeline."""

    status_history: list[WithdrawalStatusHistoryItem] = []


class WithdrawalHistoryResponse(BaseModel):
    """Paginated withdrawal history."""

    items: list[WithdrawalResponse]
    total: int


class SandboxPayoutSimulateRequest(BaseModel):
    """Trigger sandbox payout provider lifecycle simulation via signed webhook."""

    withdrawal_reference: str = Field(min_length=4, max_length=48)
    outcome: Literal["COMPLETED", "FAILED", "REJECTED"] = "COMPLETED"


class PayoutWebhookAckResponse(BaseModel):
    """Payout webhook acknowledgement."""

    received: bool
    duplicate: bool = False
    withdrawal_reference: str | None = None
    status: str | None = None
    message: str
