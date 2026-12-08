"""FastAPI routes for PRD 14 Promotions, Bonus Codes & Referrals (Sandbox Mode)."""

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.user import User
from app.modules.promotions.schemas import (
    ApplyPromoCodeRequest,
    BonusBalanceResponse,
    PromotionCampaignResponse,
    PromotionalRewardDetailResponse,
    PromotionalRewardResponse,
    ReferralAttributeRequest,
    ReferralAttributionItem,
    ReferralCodeResponse,
    ReferralOverviewResponse,
    RewardHistoryResponse,
    RewardProgressResponse,
)
from app.modules.promotions.service import (
    activate_promotion,
    apply_promotional_code,
    attribute_referral,
    get_bonus_balance,
    get_or_create_referral_code,
    get_promotion_detail,
    get_referral_overview,
    get_reward_detail,
    get_reward_progress,
    list_promotions,
    list_user_rewards,
)

promotions_router = APIRouter(prefix="/promotions", tags=["Promotions"])
referrals_router = APIRouter(prefix="/referrals", tags=["Referrals"])


@promotions_router.get("", response_model=list[PromotionCampaignResponse])
def list_active_promotions_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[PromotionCampaignResponse]:
    """List active sandbox promotional campaigns for the authenticated user."""
    return list_promotions(db, current_user)


@promotions_router.get("/bonus-balance", response_model=BonusBalanceResponse)
def get_bonus_balance_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> BonusBalanceResponse:
    """Return segregated sandbox promotional balances (separate from cash & demo)."""
    return get_bonus_balance(db, current_user.id)


@promotions_router.get("/rewards", response_model=RewardHistoryResponse)
def list_my_rewards_route(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RewardHistoryResponse:
    """List authenticated user's promotional rewards."""
    items, total = list_user_rewards(
        db, current_user.id, status_filter=status_filter, limit=limit, offset=offset
    )
    return RewardHistoryResponse(items=items, total=total)


@promotions_router.get("/history", response_model=RewardHistoryResponse)
def get_reward_history_route(
    status_filter: str | None = Query(default=None, alias="status"),
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RewardHistoryResponse:
    """Alias for reward history with filtering."""
    items, total = list_user_rewards(
        db, current_user.id, status_filter=status_filter, limit=limit, offset=offset
    )
    return RewardHistoryResponse(items=items, total=total)


@promotions_router.get(
    "/rewards/{reward_reference}",
    response_model=PromotionalRewardDetailResponse,
)
def get_reward_detail_route(
    reward_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PromotionalRewardDetailResponse:
    """Return details for an owned promotional reward."""
    return get_reward_detail(db, current_user.id, reward_reference)


@promotions_router.get(
    "/rewards/{reward_reference}/progress",
    response_model=RewardProgressResponse,
)
def get_reward_progress_route(
    reward_reference: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> RewardProgressResponse:
    """Return condition completion tracking for a reward."""
    return get_reward_progress(db, current_user.id, reward_reference)


@promotions_router.post(
    "/codes/apply",
    response_model=PromotionalRewardResponse,
    status_code=status.HTTP_201_CREATED,
)
def apply_promo_code_route(
    payload: ApplyPromoCodeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PromotionalRewardResponse:
    """Validate and apply an eligible sandbox promotional code."""
    return apply_promotional_code(db, current_user, payload.code)


@promotions_router.get("/{promotion_id}", response_model=PromotionCampaignResponse)
def get_promotion_detail_route(
    promotion_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PromotionCampaignResponse:
    """Return campaign details and eligibility for the user."""
    return get_promotion_detail(db, current_user, promotion_id)


@promotions_router.post(
    "/{promotion_id}/activate",
    response_model=PromotionalRewardResponse,
    status_code=status.HTTP_201_CREATED,
)
def activate_promotion_route(
    promotion_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> PromotionalRewardResponse:
    """Activate an eligible sandbox promotional campaign."""
    return activate_promotion(db, current_user, promotion_id)


@referrals_router.get("/overview", response_model=ReferralOverviewResponse)
def get_referral_overview_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReferralOverviewResponse:
    """Return referral code, link, stats, and attribution history."""
    return get_referral_overview(db, current_user)


@referrals_router.post("/code", response_model=ReferralCodeResponse)
def create_or_get_referral_code_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReferralCodeResponse:
    """Generate or retrieve user's personal referral code."""
    return get_or_create_referral_code(db, current_user)


@referrals_router.get("/history", response_model=list[ReferralAttributionItem])
def get_referral_history_route(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> list[ReferralAttributionItem]:
    """List authenticated user's referral attribution history."""
    return get_referral_overview(db, current_user).history


@referrals_router.post(
    "/attribute",
    response_model=ReferralAttributionItem,
    status_code=status.HTTP_201_CREATED,
)
def attribute_referral_route(
    payload: ReferralAttributeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> ReferralAttributionItem:
    """Record a referral attribution with self-referral and duplicate prevention."""
    return attribute_referral(db, current_user, payload.referral_code)
