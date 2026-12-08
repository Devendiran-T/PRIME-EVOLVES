"""PRD 12 deposit system and payment gateway tables (sandbox mode)."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0017_prd12_deposit_system"
down_revision: str | None = "0016_prd11_double_entry_ledger"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PK = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    op.create_table(
        "payment_providers",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("provider_code", sa.String(length=40), nullable=False),
        sa.Column("provider_name", sa.String(length=120), nullable=False),
        sa.Column("environment", sa.String(length=16), nullable=False, server_default="SANDBOX"),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("supports_deposits", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("supports_withdrawals", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("webhook_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("config_json", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("provider_code", name="uq_payment_providers_code"),
    )
    op.create_index("ix_payment_providers_env_enabled", "payment_providers", ["environment", "is_enabled"])

    op.create_table(
        "payment_methods",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("provider_id", PK, sa.ForeignKey("payment_providers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("method_code", sa.String(length=48), nullable=False),
        sa.Column("display_name", sa.String(length=120), nullable=False),
        sa.Column("method_type", sa.String(length=32), nullable=False),
        sa.Column("supported_currencies", sa.JSON(), nullable=False),
        sa.Column("min_amount", sa.Numeric(18, 2), nullable=False, server_default="10.00"),
        sa.Column("max_amount", sa.Numeric(18, 2), nullable=False, server_default="10000.00"),
        sa.Column("fee_type", sa.String(length=16), nullable=False, server_default="PERCENT"),
        sa.Column("fee_value", sa.Numeric(18, 4), nullable=False, server_default="0.0000"),
        sa.Column("processing_time_label", sa.String(length=64), nullable=False, server_default="Instant (Sandbox)"),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("method_code", name="uq_payment_methods_code"),
    )
    op.create_index("ix_payment_methods_provider_enabled", "payment_methods", ["provider_id", "is_enabled"])

    op.create_table(
        "sandbox_funding_wallets",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("wallet_reference", sa.String(length=40), nullable=False),
        sa.Column("environment", sa.String(length=16), nullable=False, server_default="SANDBOX"),
        sa.Column("is_production", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("available_balance", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("pending_balance", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("total_deposited", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("wallet_reference", name="uq_sandbox_funding_wallet_ref"),
        sa.UniqueConstraint("user_id", "currency", name="uq_sandbox_funding_user_currency"),
    )
    op.create_index("ix_sandbox_funding_wallets_user_id", "sandbox_funding_wallets", ["user_id"])

    op.create_table(
        "deposits",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("sandbox_wallet_id", PK, sa.ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"), nullable=True),
        sa.Column("provider_id", PK, sa.ForeignKey("payment_providers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("payment_method_id", PK, sa.ForeignKey("payment_methods.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("deposit_reference", sa.String(length=48), nullable=False),
        sa.Column("idempotency_key", sa.String(length=64), nullable=True),
        sa.Column("provider_session_id", sa.String(length=120), nullable=True),
        sa.Column("provider_transaction_id", sa.String(length=120), nullable=True),
        sa.Column("requested_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("fee_amount", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("net_amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("requested_currency", sa.String(length=16), nullable=False),
        sa.Column("settlement_currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("exchange_rate", sa.Numeric(18, 6), nullable=False, server_default="1.000000"),
        sa.Column("credited_amount", sa.Numeric(18, 2), nullable=False, server_default="0.00"),
        sa.Column("status", sa.String(length=24), nullable=False, server_default="CREATED"),
        sa.Column("environment", sa.String(length=16), nullable=False, server_default="SANDBOX"),
        sa.Column("is_credited", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("checkout_url", sa.String(length=500), nullable=True),
        sa.Column("failure_reason", sa.String(length=500), nullable=True),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("credited_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("deposit_reference", name="uq_deposits_reference"),
        sa.UniqueConstraint("idempotency_key", name="uq_deposits_idempotency_key"),
    )
    op.create_index("ix_deposits_user_id", "deposits", ["user_id"])
    op.create_index("ix_deposits_user_status_created", "deposits", ["user_id", "status", "created_at"])
    op.create_index("ix_deposits_provider_tx", "deposits", ["provider_transaction_id"])

    op.create_table(
        "payment_webhook_events",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("provider_id", PK, sa.ForeignKey("payment_providers.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("provider_event_id", sa.String(length=120), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("deposit_reference", sa.String(length=48), nullable=True),
        sa.Column("signature_valid", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("payload_json", sa.JSON(), nullable=False),
        sa.Column("processed", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("processing_result", sa.String(length=64), nullable=True),
        sa.Column("error_message", sa.String(length=500), nullable=True),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("provider_id", "provider_event_id", name="uq_webhook_provider_event_id"),
    )
    op.create_index("ix_webhook_deposit_ref", "payment_webhook_events", ["deposit_reference"])

    op.create_table(
        "deposit_status_history",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("deposit_id", PK, sa.ForeignKey("deposits.id", ondelete="CASCADE"), nullable=False),
        sa.Column("previous_status", sa.String(length=24), nullable=True),
        sa.Column("new_status", sa.String(length=24), nullable=False),
        sa.Column("source", sa.String(length=40), nullable=False),
        sa.Column("notes", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_deposit_status_hist_deposit_id", "deposit_status_history", ["deposit_id"])

    op.create_table(
        "deposit_ledger_entries",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("journal_reference", sa.String(length=48), nullable=False),
        sa.Column("deposit_id", PK, sa.ForeignKey("deposits.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("sandbox_wallet_id", PK, sa.ForeignKey("sandbox_funding_wallets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("account_code", sa.String(length=64), nullable=False),
        sa.Column("entry_side", sa.String(length=8), nullable=False),
        sa.Column("amount", sa.Numeric(18, 2), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_deposit_ledger_deposit_id", "deposit_ledger_entries", ["deposit_id"])
    op.create_index("ix_deposit_ledger_wallet_id", "deposit_ledger_entries", ["sandbox_wallet_id"])


def downgrade() -> None:
    op.drop_index("ix_deposit_ledger_wallet_id", table_name="deposit_ledger_entries")
    op.drop_index("ix_deposit_ledger_deposit_id", table_name="deposit_ledger_entries")
    op.drop_table("deposit_ledger_entries")
    op.drop_index("ix_deposit_status_hist_deposit_id", table_name="deposit_status_history")
    op.drop_table("deposit_status_history")
    op.drop_index("ix_webhook_deposit_ref", table_name="payment_webhook_events")
    op.drop_table("payment_webhook_events")
    op.drop_index("ix_deposits_provider_tx", table_name="deposits")
    op.drop_index("ix_deposits_user_status_created", table_name="deposits")
    op.drop_index("ix_deposits_user_id", table_name="deposits")
    op.drop_table("deposits")
    op.drop_index("ix_sandbox_funding_wallets_user_id", table_name="sandbox_funding_wallets")
    op.drop_table("sandbox_funding_wallets")
    op.drop_index("ix_payment_methods_provider_enabled", table_name="payment_methods")
    op.drop_table("payment_methods")
    op.drop_index("ix_payment_providers_env_enabled", table_name="payment_providers")
    op.drop_table("payment_providers")
