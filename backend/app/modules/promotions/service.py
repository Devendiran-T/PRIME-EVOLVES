"""Core PRD 14 promotion engine, promo codes, bonus accounting, and referrals."""

import secrets
from datetime import datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import desc, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.config import get_settings
from app.models.kyc import UserNotification
from app.models.system import AuditLog
from app.models.user import User
from app.modules.deposits.models import Deposit
from app.modules.promotions.models import (
    PromotionalClaim,
    PromotionalCode,
    PromotionalLedgerEntry,
    PromotionalReward,
    PromotionCampaign,
    PromotionStatusHistory,
    ReferralAttribution,
    ReferralCode,
    ReferralReward,
)
from app.modules.promotions.schemas import (
    BonusBalanceResponse,
    PromotionCampaignResponse,
    PromotionalRewardDetailResponse,
    PromotionalRewardResponse,
    ReferralAttributionItem,
    ReferralCodeResponse,
    ReferralOverviewResponse,
    RewardProgressResponse,
)


def _notify(
    db: Session,
    *,
    user_id: int,
    title: str,
    message: str,
    tone: str = "gold",
) -> None:
    db.add(
        UserNotification(
            user_id=user_id,
            event_key=f"promo_{user_id}_{secrets.token_hex(8)}",
            category="PROMOTION",
            title=title,
            message=message,
            tone=tone,
            is_read=False,
        )
    )


def ensure_sandbox_promotions_seed(db: Session) -> None:
    """Idempotently seed default sandbox promotional campaigns and promo codes."""
    now = datetime.now(timezone.utc)
    campaigns_spec = [
        {
            "campaign_code": "WELCOME_SANDBOX_100",
            "campaign_name": "Welcome Sandbox Bonus",
            "description": "One-time $100.00 non-withdrawable sandbox promotional credit for new verified accounts.",
            "promotion_type": "WELCOME",
            "reward_type": "FIXED",
            "reward_value": Decimal("100.0000"),
            "maximum_reward": Decimal("100.00"),
            "minimum_qualifying_amount": Decimal("0.00"),
            "activation_requirement": "MANUAL_ACTIVATE",
            "per_user_limit": 1,
            "usage_limit": 10000,
            "reward_expiry_days": 30,
            "terms_text": "Sandbox-only welcome promotional credit. Non-withdrawable and separate from cash and demo balances.",
            "is_featured": True,
        },
        {
            "campaign_code": "DEPOSIT_BOOST_25",
            "campaign_name": "25% Sandbox Deposit Boost",
            "description": "Receive a 25% sandbox bonus (up to $250.00) when you complete a confirmed sandbox deposit of $50+.",
            "promotion_type": "DEPOSIT",
            "reward_type": "PERCENT",
            "reward_value": Decimal("25.0000"),
            "maximum_reward": Decimal("250.00"),
            "minimum_qualifying_amount": Decimal("50.00"),
            "activation_requirement": "QUALIFYING_DEPOSIT",
            "per_user_limit": 1,
            "usage_limit": 10000,
            "reward_expiry_days": 30,
            "terms_text": "Requires a confirmed sandbox deposit >= $50.00. Promotional balance is non-withdrawable.",
            "is_featured": False,
        },
        {
            "campaign_code": "PROMO_CODE_SANDBOX",
            "campaign_name": "Promotional Code Campaign",
            "description": "Redeem eligible promotional codes (e.g. PRIMEWELCOME or SANDBOX50) for a $50.00 sandbox reward.",
            "promotion_type": "PROMO_CODE",
            "reward_type": "FIXED",
            "reward_value": Decimal("50.0000"),
            "maximum_reward": Decimal("50.00"),
            "minimum_qualifying_amount": Decimal("0.00"),
            "activation_requirement": "PROMO_CODE",
            "per_user_limit": 1,
            "usage_limit": 10000,
            "reward_expiry_days": 14,
            "terms_text": "Valid one time per user on active sandbox promo codes.",
            "is_featured": False,
        },
        {
            "campaign_code": "REFERRAL_SANDBOX_25",
            "campaign_name": "Invite & Earn Sandbox Referral",
            "description": "Earn $25.00 sandbox promotional credit for each qualified friend registration.",
            "promotion_type": "REFERRAL",
            "reward_type": "FIXED",
            "reward_value": Decimal("25.0000"),
            "maximum_reward": Decimal("500.00"),
            "minimum_qualifying_amount": Decimal("0.00"),
            "activation_requirement": "REFERRAL_QUALIFICATION",
            "per_user_limit": 20,
            "usage_limit": 50000,
            "reward_expiry_days": 30,
            "terms_text": "Self-referrals and duplicate attributions are prohibited. Rewards are sandbox-only.",
            "is_featured": False,
        },
    ]

    existing_codes = {
        c.campaign_code: c
        for c in db.scalars(select(PromotionCampaign)).all()
    }
    created_any = False
    for spec in campaigns_spec:
        if spec["campaign_code"] not in existing_codes:
            camp = PromotionCampaign(
                **spec,
                currency="USD",
                start_at=now - timedelta(days=1),
                end_at=now + timedelta(days=180),
                terms_version="v1.0-sandbox",
                status="ACTIVE",
                environment="SANDBOX",
            )
            db.add(camp)
            db.flush()
            existing_codes[spec["campaign_code"]] = camp
            created_any = True

    promo_camp = existing_codes.get("PROMO_CODE_SANDBOX")
    if promo_camp:
        existing_promo_strs = set(db.scalars(select(PromotionalCode.code)).all())
        for code_str in ("PRIMEWELCOME", "SANDBOX50"):
            if code_str not in existing_promo_strs:
                db.add(
                    PromotionalCode(
                        campaign_id=promo_camp.id,
                        code=code_str,
                        usage_limit=5000,
                        per_user_limit=1,
                        used_count=0,
                        start_at=now - timedelta(days=1),
                        expiry_at=now + timedelta(days=180),
                        is_active=True,
                    )
                )
                created_any = True

    if created_any:
        db.commit()


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


def expire_due_rewards(db: Session, user_id: int) -> None:
    """Idempotently expire rewards past expiry_at and record immutable ledger entries."""
    now = datetime.now(timezone.utc)
    due = db.scalars(
        select(PromotionalReward).where(
            PromotionalReward.user_id == user_id,
            PromotionalReward.reward_status.in_(["ACTIVE", "LOCKED"]),
            PromotionalReward.expiry_at < now,
        )
    ).all()
    if not due:
        return
    for r in due:
        prev = r.reward_status
        r.reward_status = "EXPIRED"
        db.add(
            PromotionalLedgerEntry(
                reward_id=r.id,
                user_id=user_id,
                entry_type="EXPIRE",
                amount=Decimal(r.reward_amount),
                currency=r.currency,
                reference=f"EXP-{r.reward_reference}",
                created_at=now,
            )
        )
        db.add(
            PromotionStatusHistory(
                entity_type="REWARD",
                entity_id=r.id,
                previous_status=prev,
                new_status="EXPIRED",
                reason="Promotional reward expired",
                changed_by="SYSTEM_EXPIRY_SWEEP",
                created_at=now,
            )
        )
        _notify(
            db,
            user_id=user_id,
            title="Promotional Reward Expired",
            message=f"Reward {r.reward_reference} ({r.reward_amount} {r.currency}) has expired.",
            tone="amber",
        )
    db.commit()


def _campaign_to_response(
    db: Session, camp: PromotionCampaign, user_id: int
) -> PromotionCampaignResponse:
    now = datetime.now(timezone.utc)
    claim_count = int(
        db.scalar(
            select(func.count(PromotionalClaim.id)).where(
                PromotionalClaim.user_id == user_id,
                PromotionalClaim.campaign_id == camp.id,
            )
        )
        or 0
    )
    eligible = True
    reason = None
    if camp.status != "ACTIVE":
        eligible = False
        reason = f"Campaign is {camp.status.lower()}."
    elif now < _as_utc(camp.start_at) or now > _as_utc(camp.end_at):
        eligible = False
        reason = "Campaign is outside its active window."
    elif camp.usage_limit is not None and camp.used_count >= camp.usage_limit:
        eligible = False
        reason = "Campaign usage cap reached."
    elif claim_count >= camp.per_user_limit:
        eligible = False
        reason = "Already claimed up to per-user limit."

    return PromotionCampaignResponse(
        id=camp.id,
        campaign_name=camp.campaign_name,
        campaign_code=camp.campaign_code,
        description=camp.description,
        promotion_type=camp.promotion_type,
        reward_type=camp.reward_type,
        reward_value=Decimal(camp.reward_value),
        maximum_reward=Decimal(camp.maximum_reward),
        currency=camp.currency,
        minimum_qualifying_amount=Decimal(camp.minimum_qualifying_amount),
        activation_requirement=camp.activation_requirement,
        start_at=camp.start_at,
        end_at=camp.end_at,
        per_user_limit=camp.per_user_limit,
        user_claim_count=claim_count,
        is_eligible=eligible,
        eligibility_reason=reason,
        terms_version=camp.terms_version,
        terms_text=camp.terms_text,
        status=camp.status,
        environment=camp.environment,
        is_featured=camp.is_featured,
    )


def list_promotions(db: Session, user: User) -> list[PromotionCampaignResponse]:
    """List active sandbox campaigns available to authenticated user."""
    ensure_sandbox_promotions_seed(db)
    settings = get_settings()
    now = datetime.now(timezone.utc)
    stmt = (
        select(PromotionCampaign)
        .where(
            PromotionCampaign.status == "ACTIVE",
            PromotionCampaign.start_at <= now,
            PromotionCampaign.end_at >= now,
        )
        .order_by(PromotionCampaign.is_featured.desc(), PromotionCampaign.id.asc())
    )
    if not settings.production_promotions_enabled:
        stmt = stmt.where(PromotionCampaign.environment == "SANDBOX")
    camps = db.scalars(stmt).all()
    return [_campaign_to_response(db, c, user.id) for c in camps]


def get_promotion_detail(
    db: Session, user: User, promotion_id: int
) -> PromotionCampaignResponse:
    """Fetch single campaign detail & user eligibility."""
    ensure_sandbox_promotions_seed(db)
    camp = db.scalar(
        select(PromotionCampaign).where(PromotionCampaign.id == promotion_id)
    )
    if not camp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found."
        )
    return _campaign_to_response(db, camp, user.id)


def _issue_reward_for_claim(
    *,
    db: Session,
    user: User,
    camp: PromotionCampaign,
    reward_amount: Decimal,
    qualifying_reference: str,
    promo_code: PromotionalCode | None = None,
) -> PromotionalReward:
    now = datetime.now(timezone.utc)
    claim = PromotionalClaim(
        user_id=user.id,
        campaign_id=camp.id,
        promotional_code_id=promo_code.id if promo_code else None,
        qualifying_reference=qualifying_reference,
        claim_reference=f"CLM-{now.strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}",
        reward_amount=reward_amount,
        currency=camp.currency,
        status="ISSUED",
        claimed_at=now,
        created_at=now,
    )
    db.add(claim)
    try:
        db.flush()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promotion or code has already been claimed.",
        ) from exc

    reward_ref = f"RWD-{now.strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}"
    reward = PromotionalReward(
        user_id=user.id,
        campaign_id=camp.id,
        claim_id=claim.id,
        reward_reference=reward_ref,
        reward_amount=reward_amount,
        currency=camp.currency,
        reward_status="ACTIVE",
        progress_current=Decimal(camp.minimum_qualifying_amount),
        progress_required=Decimal(camp.minimum_qualifying_amount),
        is_withdrawable=False,
        environment="SANDBOX",
        issued_at=now,
        expiry_at=now + timedelta(days=camp.reward_expiry_days),
        terms_version=camp.terms_version,
    )
    db.add(reward)
    db.flush()

    db.add(
        PromotionalLedgerEntry(
            reward_id=reward.id,
            user_id=user.id,
            entry_type="ISSUE",
            amount=reward_amount,
            currency=camp.currency,
            reference=reward_ref,
            created_at=now,
        )
    )
    db.add(
        PromotionStatusHistory(
            entity_type="REWARD",
            entity_id=reward.id,
            previous_status=None,
            new_status="ACTIVE",
            reason=f"Issued via {camp.campaign_code}",
            changed_by=f"USER:{user.id}",
            created_at=now,
        )
    )
    camp.used_count += 1
    if promo_code is not None:
        promo_code.used_count += 1

    _notify(
        db,
        user_id=user.id,
        title="Sandbox Promotional Reward Issued",
        message=f"Credited {reward_amount} {camp.currency} sandbox bonus ({camp.campaign_name}). Non-withdrawable.",
        tone="emerald",
    )
    db.add(
        AuditLog(
            actor_user_id=user.id,
            action="PROMOTION_REWARD_ISSUED",
            resource_type="promotional_reward",
            resource_id=reward_ref,
            details={
                "campaign_code": camp.campaign_code,
                "amount": str(reward_amount),
                "environment": "SANDBOX",
                "is_withdrawable": False,
            },
        )
    )
    db.commit()
    db.refresh(reward)
    return reward


def _reward_to_response(r: PromotionalReward) -> PromotionalRewardResponse:
    req = Decimal(r.progress_required)
    cur = Decimal(r.progress_current)
    pct = (
        Decimal("100.00")
        if req <= Decimal("0.00")
        else min(Decimal("100.00"), (cur * Decimal("100") / req).quantize(Decimal("0.01")))
    )
    return PromotionalRewardResponse(
        id=r.id,
        reward_reference=r.reward_reference,
        campaign_id=r.campaign_id,
        campaign_name=r.campaign.campaign_name,
        promotion_type=r.campaign.promotion_type,
        reward_amount=Decimal(r.reward_amount),
        currency=r.currency,
        reward_status=r.reward_status,
        progress_current=cur,
        progress_required=req,
        completion_percent=pct,
        is_withdrawable=r.is_withdrawable,
        environment=r.environment,
        issued_at=r.issued_at,
        expiry_at=r.expiry_at,
        terms_version=r.terms_version,
    )


def activate_promotion(
    db: Session, user: User, promotion_id: int
) -> PromotionalRewardResponse:
    """Validate campaign eligibility & conditions, then issue sandbox reward."""
    ensure_sandbox_promotions_seed(db)
    settings = get_settings()
    camp = db.scalar(
        select(PromotionCampaign).where(PromotionCampaign.id == promotion_id)
    )
    if not camp:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Promotion not found."
        )
    if camp.environment != "SANDBOX" and not settings.production_promotions_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Production promotions are disabled.",
        )

    now = datetime.now(timezone.utc)
    if camp.status != "ACTIVE" or now < _as_utc(camp.start_at) or now > _as_utc(camp.end_at):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promotion is inactive or expired.",
        )

    if camp.usage_limit is not None and camp.used_count >= camp.usage_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promotion campaign usage limit reached.",
        )

    claim_count = int(
        db.scalar(
            select(func.count(PromotionalClaim.id)).where(
                PromotionalClaim.user_id == user.id,
                PromotionalClaim.campaign_id == camp.id,
            )
        )
        or 0
    )
    if claim_count >= camp.per_user_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="You have already claimed this promotion.",
        )

    qualifying_ref = "DIRECT_ACTIVATION"
    if camp.promotion_type == "DEPOSIT" or Decimal(camp.minimum_qualifying_amount) > Decimal("0.00"):
        dep = db.scalar(
            select(Deposit)
            .where(
                Deposit.user_id == user.id,
                Deposit.status == "CREDITED",
                Deposit.credited_amount >= Decimal(camp.minimum_qualifying_amount),
            )
            .order_by(desc(Deposit.id))
        )
        if not dep:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Requires a confirmed sandbox deposit of at least {camp.minimum_qualifying_amount} {camp.currency}.",
            )
        qualifying_ref = dep.deposit_reference
        if camp.reward_type == "PERCENT":
            calc = (
                Decimal(dep.credited_amount)
                * Decimal(camp.reward_value)
                / Decimal("100")
            ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            reward_amount = min(calc, Decimal(camp.maximum_reward))
        else:
            reward_amount = Decimal(camp.reward_value).quantize(Decimal("0.01"))
    else:
        reward_amount = Decimal(camp.reward_value).quantize(Decimal("0.01"))

    reward = _issue_reward_for_claim(
        db=db,
        user=user,
        camp=camp,
        reward_amount=reward_amount,
        qualifying_reference=qualifying_ref,
    )
    return _reward_to_response(reward)


def apply_promotional_code(
    db: Session, user: User, raw_code: str
) -> PromotionalRewardResponse:
    """Validate and apply a promotional code case-insensitively."""
    ensure_sandbox_promotions_seed(db)
    norm_code = raw_code.strip().upper()
    promo = db.scalar(
        select(PromotionalCode)
        .options(selectinload(PromotionalCode.campaign))
        .where(func.upper(PromotionalCode.code) == norm_code)
    )
    if not promo:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Promotional code is invalid.",
        )

    now = datetime.now(timezone.utc)
    if not promo.is_active or now < _as_utc(promo.start_at) or now > _as_utc(promo.expiry_at):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promotional code is inactive or expired.",
        )
    if promo.usage_limit is not None and promo.used_count >= promo.usage_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promotional code usage limit reached.",
        )

    camp = promo.campaign
    if camp.status != "ACTIVE" or now < _as_utc(camp.start_at) or now > _as_utc(camp.end_at):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Associated promotional campaign is inactive or expired.",
        )

    prior = db.scalar(
        select(func.count(PromotionalClaim.id)).where(
            PromotionalClaim.user_id == user.id,
            PromotionalClaim.promotional_code_id == promo.id,
        )
    )
    if int(prior or 0) >= promo.per_user_limit:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Promotional code already redeemed.",
        )

    reward_amount = min(
        Decimal(camp.reward_value).quantize(Decimal("0.01")),
        Decimal(camp.maximum_reward),
    )
    reward = _issue_reward_for_claim(
        db=db,
        user=user,
        camp=camp,
        reward_amount=reward_amount,
        qualifying_reference=f"CODE:{norm_code}",
        promo_code=promo,
    )
    return _reward_to_response(reward)


def get_bonus_balance(db: Session, user_id: int) -> BonusBalanceResponse:
    """Compute segregated sandbox promotional balances (separate from cash/demo)."""
    expire_due_rewards(db, user_id)
    settings = get_settings()
    rows = db.scalars(
        select(PromotionalReward).where(PromotionalReward.user_id == user_id)
    ).all()
    ref_total = Decimal(
        str(
            db.scalar(
                select(func.coalesce(func.sum(ReferralReward.reward_amount), 0)).where(
                    ReferralReward.recipient_user_id == user_id,
                    ReferralReward.reward_status == "ACTIVE",
                )
            )
            or 0
        )
    )

    active = ref_total
    locked = Decimal("0.00")
    expired = Decimal("0.00")
    completed = Decimal("0.00")
    for r in rows:
        amt = Decimal(r.reward_amount)
        if r.reward_status == "ACTIVE":
            active += amt
        elif r.reward_status == "LOCKED":
            locked += amt
        elif r.reward_status == "EXPIRED":
            expired += amt
        elif r.reward_status == "COMPLETED":
            completed += amt

    total = active + locked + completed
    return BonusBalanceResponse(
        environment="SANDBOX" if not settings.production_promotions_enabled else "PRODUCTION",
        production_promotions_enabled=settings.production_promotions_enabled,
        total_promotional_credits=total.quantize(Decimal("0.01")),
        active_bonus_balance=active.quantize(Decimal("0.01")),
        locked_bonus_balance=locked.quantize(Decimal("0.01")),
        expired_bonus_balance=expired.quantize(Decimal("0.01")),
        completed_bonus_balance=completed.quantize(Decimal("0.01")),
    )


def list_user_rewards(
    db: Session,
    user_id: int,
    status_filter: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[PromotionalRewardResponse], int]:
    """List user's promotional rewards ordered newest first."""
    expire_due_rewards(db, user_id)
    base = select(PromotionalReward).where(PromotionalReward.user_id == user_id)
    if status_filter:
        base = base.where(PromotionalReward.reward_status == status_filter.strip().upper())

    total = int(db.scalar(select(func.count()).select_from(base.subquery())) or 0)
    rows = db.scalars(
        base.options(selectinload(PromotionalReward.campaign))
        .order_by(desc(PromotionalReward.issued_at), desc(PromotionalReward.id))
        .limit(limit)
        .offset(offset)
    ).all()
    return [_reward_to_response(r) for r in rows], total


def get_reward_detail(
    db: Session, user_id: int, reward_reference: str
) -> PromotionalRewardDetailResponse:
    """Return owned reward details and terms."""
    expire_due_rewards(db, user_id)
    r = db.scalar(
        select(PromotionalReward)
        .options(selectinload(PromotionalReward.campaign))
        .where(
            PromotionalReward.user_id == user_id,
            PromotionalReward.reward_reference == reward_reference,
        )
    )
    if not r:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Reward not found."
        )
    base = _reward_to_response(r)
    return PromotionalRewardDetailResponse(
        **base.model_dump(), terms_text=r.campaign.terms_text
    )


def get_reward_progress(
    db: Session, user_id: int, reward_reference: str
) -> RewardProgressResponse:
    """Return condition completion tracking for a reward."""
    detail = get_reward_detail(db, user_id, reward_reference)
    rem = max(Decimal("0.00"), detail.progress_required - detail.progress_current)
    cond = (
        "No additional turnover/deposit requirement"
        if detail.progress_required <= Decimal("0.00")
        else f"Qualifying deposit >= {detail.progress_required} {detail.currency}"
    )
    return RewardProgressResponse(
        reward_reference=detail.reward_reference,
        reward_status=detail.reward_status,
        required_condition=cond,
        progress_current=detail.progress_current,
        progress_required=detail.progress_required,
        remaining_requirement=rem,
        completion_percent=detail.completion_percent,
        expiry_at=detail.expiry_at,
        is_withdrawable=False,
    )


def get_or_create_referral_code(db: Session, user: User) -> ReferralCodeResponse:
    """Retrieve or generate one personal referral code for user."""
    settings = get_settings()
    rc = db.scalar(select(ReferralCode).where(ReferralCode.user_id == user.id))
    if not rc:
        rc = ReferralCode(
            user_id=user.id,
            referral_code=f"PE-{user.id}-{secrets.token_hex(3).upper()}",
            is_active=True,
            created_at=datetime.now(timezone.utc),
        )
        db.add(rc)
        db.commit()
        db.refresh(rc)

    link = f"{settings.frontend_url.rstrip('/')}/register?ref={rc.referral_code}"
    return ReferralCodeResponse(
        referral_code=rc.referral_code,
        referral_link=link,
        is_active=rc.is_active,
        created_at=rc.created_at,
    )


def attribute_referral(
    db: Session, referred_user: User, referral_code_str: str
) -> ReferralAttributionItem:
    """Attribute a newly registered user to a referrer, preventing self/duplicate attribution."""
    ensure_sandbox_promotions_seed(db)
    code_norm = referral_code_str.strip().upper()
    rc = db.scalar(
        select(ReferralCode).where(
            func.upper(ReferralCode.referral_code) == code_norm,
            ReferralCode.is_active.is_(True),
        )
    )
    if not rc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Referral code not found."
        )
    if rc.user_id == referred_user.id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Self-referral is not permitted.",
        )

    existing = db.scalar(
        select(ReferralAttribution).where(
            ReferralAttribution.referred_user_id == referred_user.id
        )
    )
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User already has a referral attribution.",
        )

    camp = db.scalar(
        select(PromotionCampaign).where(
            PromotionCampaign.campaign_code == "REFERRAL_SANDBOX_25"
        )
    )
    now = datetime.now(timezone.utc)
    qualified = bool(referred_user.email_verified and referred_user.status == "ACTIVE")
    attr = ReferralAttribution(
        referrer_user_id=rc.user_id,
        referred_user_id=referred_user.id,
        referral_code_id=rc.id,
        campaign_id=camp.id if camp else None,
        attribution_status="REGISTERED",
        qualifying_status="QUALIFIED" if qualified else "PENDING",
        created_at=now,
    )
    db.add(attr)
    db.flush()

    reward_amt: Decimal | None = None
    reward_status: str | None = None
    if qualified:
        reward_amt = Decimal("25.00")
        reward_status = "ACTIVE"
        ref_rwd = ReferralReward(
            referral_attribution_id=attr.id,
            reward_reference=f"REFR-{now.strftime('%Y%m%d')}-{secrets.token_hex(4).upper()}",
            recipient_user_id=rc.user_id,
            reward_amount=reward_amt,
            currency="USD",
            reward_status="ACTIVE",
            created_at=now,
        )
        db.add(ref_rwd)
        _notify(
            db,
            user_id=rc.user_id,
            title="Referral Reward Issued",
            message=f"A referred user qualified! Credited {reward_amt} USD sandbox referral reward.",
            tone="emerald",
        )
    else:
        _notify(
            db,
            user_id=rc.user_id,
            title="New Referral Registered",
            message="Your referral registered and is pending qualification.",
            tone="gold",
        )

    db.commit()
    return ReferralAttributionItem(
        id=attr.id,
        referred_user_id=attr.referred_user_id,
        attribution_status=attr.attribution_status,
        qualifying_status=attr.qualifying_status,
        reward_amount=reward_amt,
        reward_status=reward_status,
        created_at=attr.created_at,
    )


def get_referral_overview(db: Session, user: User) -> ReferralOverviewResponse:
    """Return user's referral code, invite stats, and attribution history."""
    code_info = get_or_create_referral_code(db, user)
    attrs = db.scalars(
        select(ReferralAttribution)
        .where(ReferralAttribution.referrer_user_id == user.id)
        .order_by(desc(ReferralAttribution.created_at))
    ).all()
    rewards_by_attr = {
        rr.referral_attribution_id: rr
        for rr in db.scalars(
            select(ReferralReward).where(ReferralReward.recipient_user_id == user.id)
        ).all()
    }

    history: list[ReferralAttributionItem] = []
    eligible_cnt = 0
    pending_cnt = 0
    total_rwd = Decimal("0.00")
    for a in attrs:
        if a.qualifying_status == "QUALIFIED":
            eligible_cnt += 1
        elif a.qualifying_status == "PENDING":
            pending_cnt += 1
        rr = rewards_by_attr.get(a.id)
        if rr:
            total_rwd += Decimal(rr.reward_amount)
        history.append(
            ReferralAttributionItem(
                id=a.id,
                referred_user_id=a.referred_user_id,
                attribution_status=a.attribution_status,
                qualifying_status=a.qualifying_status,
                reward_amount=Decimal(rr.reward_amount) if rr else None,
                reward_status=rr.reward_status if rr else None,
                created_at=a.created_at,
            )
        )

    return ReferralOverviewResponse(
        referral_code=code_info.referral_code,
        referral_link=code_info.referral_link,
        total_invitations=len(attrs),
        registered_referrals=len(attrs),
        eligible_referrals=eligible_cnt,
        pending_referrals=pending_cnt,
        total_referral_rewards=total_rwd.quantize(Decimal("0.01")),
        history=history,
    )
