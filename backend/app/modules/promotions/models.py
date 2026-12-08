"""PRD 14 Bonuses, Promotions & Referral Rewards ORM models (Sandbox Only)."""

from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class PromotionCampaign(Base, TimestampMixin):
    """Configurable promotional campaign definition (sandbox / non-withdrawable)."""

    __tablename__ = "promotion_campaigns"
    __table_args__ = (
        Index("ix_promotion_campaigns_status_dates", "status", "start_at", "end_at"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    campaign_name: Mapped[str] = mapped_column(String(150), nullable=False)
    campaign_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    description: Mapped[str] = mapped_column(Text, nullable=False)
    promotion_type: Mapped[str] = mapped_column(String(40), nullable=False)
    reward_type: Mapped[str] = mapped_column(String(32), nullable=False)  # FIXED | PERCENT
    reward_value: Mapped[Decimal] = mapped_column(Numeric(18, 4), nullable=False)
    maximum_reward: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    minimum_qualifying_amount: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    banner_image: Mapped[str | None] = mapped_column(String(300), nullable=True)
    eligible_user_groups: Mapped[list[str] | None] = mapped_column(JSON, nullable=True)
    activation_requirement: Mapped[str] = mapped_column(
        String(64), nullable=False, default="MANUAL_ACTIVATE"
    )
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    end_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    usage_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    used_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    per_user_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    reward_expiry_days: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    terms_version: Mapped[str] = mapped_column(
        String(32), nullable=False, default="v1.0-sandbox"
    )
    terms_text: Mapped[str] = mapped_column(Text, nullable=False)
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE"
    )  # DRAFT | ACTIVE | PAUSED | EXPIRED | CANCELLED
    environment: Mapped[str] = mapped_column(
        String(16), nullable=False, default="SANDBOX"
    )
    is_featured: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)


class PromotionalCode(Base, TimestampMixin):
    """Redeemable promotional code linked to a PromotionCampaign."""

    __tablename__ = "promotional_codes"
    __table_args__ = (
        Index("ix_promotional_codes_campaign_active", "campaign_id", "is_active"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    campaign_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"),
        nullable=False,
    )
    code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    usage_limit: Mapped[int | None] = mapped_column(Integer, nullable=True)
    per_user_limit: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    used_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    start_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expiry_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    campaign: Mapped["PromotionCampaign"] = relationship()


class PromotionalClaim(Base):
    """Immutable claim record preventing duplicate campaign/code activations."""

    __tablename__ = "promotional_claims"
    __table_args__ = (
        Index("ix_promotional_claims_user_campaign", "user_id", "campaign_id"),
        UniqueConstraint(
            "user_id",
            "campaign_id",
            "qualifying_reference",
            name="uq_promotional_claims_user_camp_ref",
        ),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    campaign_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"),
        nullable=False,
    )
    promotional_code_id: Mapped[int | None] = mapped_column(
        PKType,
        ForeignKey("promotional_codes.id", ondelete="RESTRICT"),
        nullable=True,
    )
    qualifying_reference: Mapped[str] = mapped_column(
        String(80), nullable=False, default="DIRECT_ACTIVATION"
    )
    claim_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    reward_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ISSUED"
    )
    claimed_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    campaign: Mapped["PromotionCampaign"] = relationship()


class PromotionalReward(Base):
    """Non-withdrawable sandbox promotional reward balance record."""

    __tablename__ = "promotional_rewards"
    __table_args__ = (
        Index("ix_promotional_rewards_user_status", "user_id", "reward_status"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    campaign_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"),
        nullable=False,
    )
    claim_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("promotional_claims.id", ondelete="RESTRICT"),
        nullable=False,
        unique=True,
    )
    reward_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    reward_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    reward_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE"
    )  # ACTIVE | LOCKED | COMPLETED | EXPIRED | CANCELLED | UNDER_REVIEW
    progress_current: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    progress_required: Mapped[Decimal] = mapped_column(
        Numeric(18, 2), nullable=False, default=Decimal("0.00")
    )
    is_withdrawable: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False
    )
    environment: Mapped[str] = mapped_column(
        String(16), nullable=False, default="SANDBOX"
    )
    issued_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    expiry_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    terms_version: Mapped[str] = mapped_column(
        String(32), nullable=False, default="v1.0-sandbox"
    )

    campaign: Mapped["PromotionCampaign"] = relationship()
    claim: Mapped["PromotionalClaim"] = relationship()


class PromotionalLedgerEntry(Base):
    """Immutable promotional accounting ledger (separate from cash & demo wallets)."""

    __tablename__ = "promotional_ledger_entries"
    __table_args__ = (
        Index("ix_promo_ledger_user_reward", "user_id", "reward_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    reward_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("promotional_rewards.id", ondelete="RESTRICT"),
        nullable=False,
    )
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    entry_type: Mapped[str] = mapped_column(
        String(32), nullable=False
    )  # ISSUE | LOCK | UNLOCK | EXPIRE | CANCEL | ADJUSTMENT
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    reference: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ReferralCode(Base):
    """One unique personal referral code per user."""

    __tablename__ = "referral_codes"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True
    )
    referral_code: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ReferralAttribution(Base):
    """Single attribution record per referred user (prevents duplicates & self-referrals)."""

    __tablename__ = "referral_attributions"
    __table_args__ = (
        Index("ix_referral_attr_referrer", "referrer_user_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    referrer_user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    referred_user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, unique=True
    )
    referral_code_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("referral_codes.id", ondelete="RESTRICT"), nullable=False
    )
    campaign_id: Mapped[int | None] = mapped_column(
        PKType,
        ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"),
        nullable=True,
    )
    attribution_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="REGISTERED"
    )
    qualifying_status: Mapped[str] = mapped_column(
        String(32), nullable=False, default="PENDING"
    )  # PENDING | QUALIFIED | REJECTED
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class ReferralReward(Base):
    """Sandbox referral reward issued when qualifying conditions are met."""

    __tablename__ = "referral_rewards"
    __table_args__ = (
        UniqueConstraint(
            "referral_attribution_id",
            "recipient_user_id",
            name="uq_referral_reward_attr_recipient",
        ),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    referral_attribution_id: Mapped[int] = mapped_column(
        PKType,
        ForeignKey("referral_attributions.id", ondelete="RESTRICT"),
        nullable=False,
    )
    reward_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    recipient_user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    reward_amount: Mapped[Decimal] = mapped_column(Numeric(18, 2), nullable=False)
    currency: Mapped[str] = mapped_column(String(16), nullable=False, default="USD")
    reward_status: Mapped[str] = mapped_column(
        String(24), nullable=False, default="ACTIVE"
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class PromotionStatusHistory(Base):
    """Immutable status transition log across campaigns, claims, rewards, and referrals."""

    __tablename__ = "promotion_status_history"
    __table_args__ = (
        Index("ix_promo_status_hist_entity", "entity_type", "entity_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    entity_type: Mapped[str] = mapped_column(String(32), nullable=False)
    entity_id: Mapped[int] = mapped_column(PKType, nullable=False)
    previous_status: Mapped[str | None] = mapped_column(String(32), nullable=True)
    new_status: Mapped[str] = mapped_column(String(32), nullable=False)
    reason: Mapped[str | None] = mapped_column(String(500), nullable=True)
    changed_by: Mapped[str] = mapped_column(String(64), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
