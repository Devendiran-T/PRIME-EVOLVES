"""PRD 13 withdrawal system and payout management tables (sandbox mode)."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0018_prd13_withdrawal_system"
down_revision: str | None = "0017_prd12_deposit_system"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PK = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    op.create_table(
        "payout_methods",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("provider_id", PK, sa.ForeignKey("payment_providers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("method_name", sa.String(length=120), nullable=False),
        sa.Column("method_code", sa.String(length=48), nullable=False),
        sa.Column("category", sa.String(length=32), nullable=False),
        sa.Column("supported_currencies", sa.JSON(), nullable=False),
        sa.Column("minimum_amount", sa.Numeric(18, 2), nullable=False, server_default="10.00"),
        sa.Column("maximum_amount", sa.Numeric(18, 2), nullable=False, server_default="10000.00"),
        sa.Column("fee_configuration", sa.JSON(), nullable=False),
        sa.Column("processing_time", sa.String(length=64), nullable=False, server_default="1–2 mins (Sandbox)"),
        sa.Column("verification_required", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("method_code", name="uq_payout_methods_code"),
    )
    op.create_index("ix_payout_methods_provider_enabled", "payout_methods", ["provider_id", "is_enabled"])

    op.create_table(
        "payout_destinations",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("method_id", PK, sa.ForeignKey("payout_methods.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("destination_type", sa.String(length=32), nullable=False),
        sa.Column("account_holder_name", sa.String(length=150), nullable=False),
        sa.Column("encrypted_destination_data", sa.Text(), nullable=False),
        sa.Column("masked_destination", sa.String(length=120), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("country", sa.String(length=64), nullable=False, server_default="US"),
        sa.Column("verification_status", sa.String(length=32), nullable=False, server_default="UNVERIFIED"),
        sa.Column("verification_reference", sa.String(length=80), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_payout_destinations_user_id", "payout_destinations", ["user_id"])
    op.create_index("ix_payout_destinations_user_active", "payout_destinations", ["user_id", "is_active"])

    op.create_table(
        "withdrawals",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("wallet_id", PK, sa.ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("withdrawal_reference", sa.String(length=48), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=True),
        sa.Column("payout_destination_id", PK, sa.ForeignKey("payout_destinations.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("method_id", PK, sa.ForeignKey("payout_methods.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider_id", PK, sa.ForeignKey("payment_providers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider_payout_reference", sa.String(length=120), nullable=True),
        sa.Column("requested_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("fee_amount", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("final_payout_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="REQUESTED"),
        sa.Column("environment", sa.String(length=16), nullable=False, server_default="SANDBOX"),
        sa.Column("reservation_state", sa.String(length=24), nullable=False, server_default="RESERVED"),
        sa.Column("review_reason", sa.String(length=500), nullable=True),
        sa.Column("failure_reason", sa.String(length=500), nullable=True),
        sa.Column("requested_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("approved_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("withdrawal_reference", name="uq_withdrawals_reference"),
        sa.UniqueConstraint("idempotency_key", name="uq_withdrawals_idempotency_key"),
    )
    op.create_index("ix_withdrawals_user_id", "withdrawals", ["user_id"])
    op.create_index("ix_withdrawals_user_status_created", "withdrawals", ["user_id", "status", "created_at"])
    op.create_index("ix_withdrawals_provider_ref", "withdrawals", ["provider_payout_reference"])

    op.create_table(
        "withdrawal_status_history",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("withdrawal_id", PK, sa.ForeignKey("withdrawals.id", ondelete="CASCADE"), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.Column("changed_by", sa.String(length=64), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_withdrawal_status_hist_wid", "withdrawal_status_history", ["withdrawal_id"])

    op.create_table(
        "payout_provider_events",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("provider_id", PK, sa.ForeignKey("payment_providers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider_event_id", sa.String(length=120), nullable=False),
        sa.Column("withdrawal_id", PK, sa.ForeignKey("withdrawals.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("signature_verified", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("processing_status", sa.String(length=64), nullable=False),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("provider_id", "provider_event_id", name="uq_payout_provider_event_id"),
    )
    op.create_index("ix_payout_events_withdrawal_id", "payout_provider_events", ["withdrawal_id"])

    op.create_table(
        "withdrawal_ledger_entries",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("journal_reference", sa.String(length=48), nullable=False),
        sa.Column("withdrawal_id", PK, sa.ForeignKey("withdrawals.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("wallet_id", PK, sa.ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("entry_type", sa.String(length=32), nullable=False),
        sa.Column("account_code", sa.String(length=64), nullable=False),
        sa.Column("entry_side", sa.String(length=8), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False),
        sa.Column("notes", sa.String(length=255), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_withdrawal_ledger_wid", "withdrawal_ledger_entries", ["withdrawal_id"])
    op.create_index("ix_withdrawal_ledger_wallet", "withdrawal_ledger_entries", ["wallet_id"])


def downgrade() -> None:
    op.drop_index("ix_withdrawal_ledger_wallet", table_name="withdrawal_ledger_entries")
    op.drop_index("ix_withdrawal_ledger_wid", table_name="withdrawal_ledger_entries")
    op.drop_table("withdrawal_ledger_entries")
    op.drop_index("ix_payout_events_withdrawal_id", table_name="payout_provider_events")
    op.drop_table("payout_provider_events")
    op.drop_index("ix_withdrawal_status_hist_wid", table_name="withdrawal_status_history")
    op.drop_table("withdrawal_status_history")
    op.drop_index("ix_withdrawals_provider_ref", table_name="withdrawals")
    op.drop_index("ix_withdrawals_user_status_created", table_name="withdrawals")
    op.drop_index("ix_withdrawals_user_id", table_name="withdrawals")
    op.drop_table("withdrawals")
    op.drop_index("ix_payout_destinations_user_active", table_name="payout_destinations")
    op.drop_index("ix_payout_destinations_user_id", table_name="payout_destinations")
    op.drop_table("payout_destinations")
    op.drop_index("ix_payout_methods_provider_enabled", table_name="payout_methods")
    op.drop_table("payout_methods")
