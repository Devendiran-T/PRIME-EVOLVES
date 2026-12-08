"""PRD 14 bonuses, promotions, promotional codes, and referral rewards tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0019_prd14_bonuses_promotions"
down_revision: str | None = "0018_prd13_withdrawal_system"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PK = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    op.create_table(
        "promotion_campaigns",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("campaign_name", sa.String(length=150), nullable=False),
        sa.Column("campaign_code", sa.String(length=48), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("promotion_type", sa.String(length=40), nullable=False),
        sa.Column("reward_type", sa.String(length=32), nullable=False),
        sa.Column("reward_value", sa.Numeric(18, 4), nullable=False),
        sa.Column("maximum_reward", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("minimum_qualifying_amount", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("banner_image", sa.String(length=300), nullable=True),
        sa.Column("eligible_user_groups", sa.JSON(), nullable=True),
        sa.Column("activation_requirement", sa.String(length=64), nullable=False, server_default="MANUAL_ACTIVATE"),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("usage_limit", sa.Integer(), nullable=True),
        sa.Column("used_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("per_user_limit", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("reward_expiry_days", sa.Integer(), nullable=False, server_default="30"),
        sa.Column("terms_version", sa.String(length=32), nullable=False, server_default="v1.0-sandbox"),
        sa.Column("terms_text", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("environment", sa.String(length=16), nullable=False, server_default="SANDBOX"),
        sa.Column("is_featured", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("campaign_code", name="uq_promotion_campaigns_code"),
    )
    op.create_index("ix_promotion_campaigns_status_dates", "promotion_campaigns", ["status", "start_at", "end_at"])

    op.create_table(
        "promotional_codes",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("campaign_id", PK, sa.ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("code", sa.String(length=48), nullable=False),
        sa.Column("usage_limit", sa.Integer(), nullable=True),
        sa.Column("per_user_limit", sa.Integer(), nullable=False, server_default="1"),
        sa.Column("used_count", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("start_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expiry_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("code", name="uq_promotional_codes_code"),
    )
    op.create_index("ix_promotional_codes_campaign_active", "promotional_codes", ["campaign_id", "is_active"])

    op.create_table(
        "promotional_claims",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", PK, sa.ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("promotional_code_id", PK, sa.ForeignKey("promotional_codes.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("qualifying_reference", sa.String(length=80), nullable=False, server_default="DIRECT_ACTIVATION"),
        sa.Column("claim_reference", sa.String(length=48), nullable=False),
        sa.Column("reward_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="ISSUED"),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("claim_reference", name="uq_promotional_claims_ref"),
        sa.UniqueConstraint("user_id", "campaign_id", "qualifying_reference", name="uq_promotional_claims_user_camp_ref"),
    )
    op.create_index("ix_promotional_claims_user_id", "promotional_claims", ["user_id"])
    op.create_index("ix_promotional_claims_user_campaign", "promotional_claims", ["user_id", "campaign_id"])

    op.create_table(
        "promotional_rewards",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", PK, sa.ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("claim_id", PK, sa.ForeignKey("promotional_claims.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("reward_reference", sa.String(length=48), nullable=False),
        sa.Column("reward_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("reward_status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("progress_current", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("progress_required", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("is_withdrawable", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("environment", sa.String(length=16), nullable=False, server_default="SANDBOX"),
        sa.Column("issued_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expiry_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("terms_version", sa.String(length=32), nullable=False, server_default="v1.0-sandbox"),
        sa.UniqueConstraint("claim_id", name="uq_promotional_rewards_claim_id"),
        sa.UniqueConstraint("reward_reference", name="uq_promotional_rewards_ref"),
    )
    op.create_index("ix_promotional_rewards_user_id", "promotional_rewards", ["user_id"])
    op.create_index("ix_promotional_rewards_user_status", "promotional_rewards", ["user_id", "reward_status"])

    op.create_table(
        "promotional_ledger_entries",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("reward_id", PK, sa.ForeignKey("promotional_rewards.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("entry_type", sa.String(length=32), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("reference", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_promo_ledger_user_reward", "promotional_ledger_entries", ["user_id", "reward_id"])

    op.create_table(
        "referral_codes",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("referral_code", sa.String(length=32), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", name="uq_referral_codes_user_id"),
        sa.UniqueConstraint("referral_code", name="uq_referral_codes_code"),
    )

    op.create_table(
        "referral_attributions",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("referrer_user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("referred_user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("referral_code_id", PK, sa.ForeignKey("referral_codes.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("campaign_id", PK, sa.ForeignKey("promotion_campaigns.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("attribution_status", sa.String(length=32), nullable=False, server_default="REGISTERED"),
        sa.Column("qualifying_status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("referred_user_id", name="uq_referral_attr_referred_user"),
    )
    op.create_index("ix_referral_attr_referrer", "referral_attributions", ["referrer_user_id"])

    op.create_table(
        "referral_rewards",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("referral_attribution_id", PK, sa.ForeignKey("referral_attributions.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("reward_reference", sa.String(length=48), nullable=False),
        sa.Column("recipient_user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("reward_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("reward_status", sa.String(length=24), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("reward_reference", name="uq_referral_rewards_ref"),
        sa.UniqueConstraint("referral_attribution_id", "recipient_user_id", name="uq_referral_reward_attr_recipient"),
    )
    op.create_index("ix_referral_rewards_recipient", "referral_rewards", ["recipient_user_id"])

    op.create_table(
        "promotion_status_history",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("entity_type", sa.String(length=32), nullable=False),
        sa.Column("entity_id", PK, nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("changed_by", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_promo_status_hist_entity", "promotion_status_history", ["entity_type", "entity_id"])


def downgrade() -> None:
    op.drop_index("ix_promo_status_hist_entity", table_name="promotion_status_history")
    op.drop_table("promotion_status_history")
    op.drop_index("ix_referral_rewards_recipient", table_name="referral_rewards")
    op.drop_table("referral_rewards")
    op.drop_index("ix_referral_attr_referrer", table_name="referral_attributions")
    op.drop_table("referral_attributions")
    op.drop_table("referral_codes")
    op.drop_index("ix_promo_ledger_user_reward", table_name="promotional_ledger_entries")
    op.drop_table("promotional_ledger_entries")
    op.drop_index("ix_promotional_rewards_user_status", table_name="promotional_rewards")
    op.drop_index("ix_promotional_rewards_user_id", table_name="promotional_rewards")
    op.drop_table("promotional_rewards")
    op.drop_index("ix_promotional_claims_user_campaign", table_name="promotional_claims")
    op.drop_index("ix_promotional_claims_user_id", table_name="promotional_claims")
    op.drop_table("promotional_claims")
    op.drop_index("ix_promotional_codes_campaign_active", table_name="promotional_codes")
    op.drop_table("promotional_codes")
    op.drop_index("ix_promotion_campaigns_status_dates", table_name="promotion_campaigns")
    op.drop_table("promotion_campaigns")
