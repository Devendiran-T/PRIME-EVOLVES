"""Pydantic schemas for PRD 14 Bonuses, Promotions & Referral Rewards."""

from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, Field


class PromotionCampaignResponse(BaseModel):
    """Public/user-facing campaign configuration and eligibility state."""

    id: int
    campaign_name: str
    campaign_code: str
    description: str
    promotion_type: str
    reward_type: str
    reward_value: Decimal
    maximum_reward: Decimal
    currency: str
    minimum_qualifying_amount: Decimal
    activation_requirement: str
    start_at: datetime
    end_at: datetime
    per_user_limit: int
    user_claim_count: int = 0
    is_eligible: bool = True
    eligibility_reason: str | None = None
    terms_version: str
    terms_text: str
    status: str
    environment: str
    is_featured: bool


class ApplyPromoCodeRequest(BaseModel):
    """Request payload to validate and apply a promotional code."""

    code: str = Field(min_length=2, max_length=48)


class PromotionalRewardResponse(BaseModel):
    """Promotional reward record (non-withdrawable sandbox credit)."""

    id: int
    reward_reference: str
    campaign_id: int
    campaign_name: str
    promotion_type: str
    reward_amount: Decimal
    currency: str
    reward_status: str
    progress_current: Decimal
    progress_required: Decimal
    completion_percent: Decimal
    is_withdrawable: bool
    environment: str
    issued_at: datetime
    expiry_at: datetime
    terms_version: str


class PromotionalRewardDetailResponse(PromotionalRewardResponse):
    """Extended reward details with terms text."""

    terms_text: str


class RewardProgressResponse(BaseModel):
    """Condition tracking progress for a promotional reward."""

    reward_reference: str
    reward_status: str
    required_condition: str
    progress_current: Decimal
    progress_required: Decimal
    remaining_requirement: Decimal
    completion_percent: Decimal
    expiry_at: datetime
    is_withdrawable: bool = False


class BonusBalanceResponse(BaseModel):
    """Promotional balance summary strictly separated from cash and demo wallets."""

    environment: str
    production_promotions_enabled: bool
    currency: str = "USD"
    total_promotional_credits: Decimal
    active_bonus_balance: Decimal
    locked_bonus_balance: Decimal
    expired_bonus_balance: Decimal
    completed_bonus_balance: Decimal
    is_withdrawable: bool = False
    cash_balance_isolated: bool = True
    demo_balance_isolated: bool = True


class RewardHistoryResponse(BaseModel):
    """Paginated user rewards list."""

    items: list[PromotionalRewardResponse]
    total: int


class ReferralCodeResponse(BaseModel):
    """User's personal referral code and share link."""

    referral_code: str
    referral_link: str
    is_active: bool
    created_at: datetime


class ReferralAttributionItem(BaseModel):
    """Single referral attribution and reward status entry."""

    id: int
    referred_user_id: int
    attribution_status: str
    qualifying_status: str
    reward_amount: Decimal | None = None
    reward_status: str | None = None
    created_at: datetime


class ReferralOverviewResponse(BaseModel):
    """Referral dashboard summary and history."""

    referral_code: str
    referral_link: str
    total_invitations: int
    registered_referrals: int
    eligible_referrals: int
    pending_referrals: int
    total_referral_rewards: Decimal
    currency: str = "USD"
    history: list[ReferralAttributionItem] = []


class ReferralAttributeRequest(BaseModel):
    """Apply a referrer's code to the authenticated newly-registered user."""

    referral_code: str = Field(min_length=3, max_length=32)
