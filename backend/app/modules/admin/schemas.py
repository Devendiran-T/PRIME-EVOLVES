"""Pydantic schemas for PRD 17 Admin & Operations Management Panel."""

from datetime import datetime
from decimal import Decimal
from typing import Any, Literal

from pydantic import BaseModel, Field


class AdminDashboardOverviewOut(BaseModel):
    total_registered_users: int
    active_users: int
    suspended_users: int
    pending_kyc_reviews: int
    approved_kyc_accounts: int
    total_demo_trades: int
    open_trades: int
    settled_trades: int
    pending_deposits: int
    confirmed_deposits: int
    pending_withdrawals: int
    completed_withdrawals: int
    total_demo_wallet_balances: Decimal
    open_support_tickets: int
    real_trading_enabled: bool
    production_deposits_enabled: bool
    production_withdrawals_enabled: bool
    production_promotions_enabled: bool


class AdminUserStatusUpdateRequest(BaseModel):
    status: Literal["ACTIVE", "SUSPENDED"]
    reason: str = Field(min_length=3, max_length=500)


class AdminWithdrawalReviewRequest(BaseModel):
    decision: Literal["APPROVE", "REJECT", "HOLD"]
    reason: str = Field(min_length=3, max_length=500)


class AdminAssetUpdateRequest(BaseModel):
    display_name: str | None = Field(default=None, min_length=2, max_length=120)
    is_active: bool | None = None
    is_tradable: bool | None = None


class AdminSupportTicketPatchRequest(BaseModel):
    status: Literal[
        "OPEN",
        "ASSIGNED",
        "IN_PROGRESS",
        "WAITING_FOR_USER",
        "RESOLVED",
        "CLOSED",
    ] | None = None
    priority: Literal["LOW", "NORMAL", "HIGH", "URGENT"] | None = None
    assigned_agent_id: int | None = None


class AdminSupportReplyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


class AdminPromotionPatchRequest(BaseModel):
    status: Literal["ACTIVE", "PAUSED", "EXPIRED", "CANCELLED"]
    reason: str = Field(min_length=3, max_length=300)


class AdminFeatureFlagPatchRequest(BaseModel):
    flag_key: str
    is_enabled: bool
    reason: str = Field(min_length=3, max_length=300)


class AssignAdminRoleRequest(BaseModel):
    user_id: int = Field(gt=0)
    role_code: str = Field(min_length=2, max_length=48)
    reason: str = Field(min_length=3, max_length=300)


class AdminRoleOut(BaseModel):
    id: int
    role_code: str
    role_name: str
    description: str
    permissions: list[str]


class AdminAuditLogOut(BaseModel):
    audit_reference: str
    actor_user_id: int
    role_name: str
    action: str
    target_entity: str
    target_id: str | None
    previous_value: dict[str, Any] | None
    new_value: dict[str, Any] | None
    reason: str | None
    created_at: datetime


class IntegrationHealthItemOut(BaseModel):
    service_name: str
    status: str
    environment: str
    details: str
