"""Trading engine tables: trades, snapshots, contract configs, events, demo ledger, settlement jobs.

Revision ID: 0004_trading_engine_tables
Revises: 0003_market_data_tables
Create Date: 2026-12-06 10:35:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_trading_engine_tables"
down_revision: Union[str, None] = "0003_market_data_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE_KWARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def upgrade() -> None:
    op.create_table(
        "trades",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("public_trade_id", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("asset_id", sa.BigInteger(), nullable=False),
        sa.Column("provider_id", sa.BigInteger(), nullable=False),
        sa.Column("account_type", sa.String(length=16), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("direction", sa.String(length=8), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False),
        sa.Column("payout_percentage", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("entry_price", sa.Numeric(precision=18, scale=10), nullable=False),
        sa.Column("entry_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("expiry_duration", sa.Integer(), nullable=False),
        sa.Column("expiry_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("settlement_price", sa.Numeric(precision=18, scale=10), nullable=True),
        sa.Column("settlement_timestamp", sa.DateTime(timezone=True), nullable=True),
        sa.Column("profit_loss", sa.Numeric(precision=18, scale=8), nullable=True),
        sa.Column("total_return", sa.Numeric(precision=18, scale=8), nullable=True),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="OPEN"),
        sa.Column("result", sa.String(length=16), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["provider_id"], ["market_providers.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("public_trade_id"),
        sa.UniqueConstraint("account_id", "idempotency_key", name="uq_trades_account_idempotency"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_trades_account_status", "trades", ["account_id", "status"], unique=False)
    op.create_index("ix_trades_expiry_status", "trades", ["expiry_timestamp", "status"], unique=False)
    op.create_index("ix_trades_user_status", "trades", ["user_id", "status"], unique=False)

    op.create_table(
        "trade_price_snapshots",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("trade_id", sa.BigInteger(), nullable=False),
        sa.Column("snapshot_type", sa.String(length=16), nullable=False),
        sa.Column("provider_id", sa.BigInteger(), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("price", sa.Numeric(precision=18, scale=10), nullable=False),
        sa.Column("provider_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["provider_id"], ["market_providers.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trade_id"], ["trades.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_trade_snapshots_trade", "trade_price_snapshots", ["trade_id", "snapshot_type"], unique=False)

    op.create_table(
        "trade_contract_configs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("asset_id", sa.BigInteger(), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("account_type", sa.String(length=16), nullable=False, server_default="DEMO"),
        sa.Column("expiry_duration", sa.Integer(), nullable=False),
        sa.Column("payout_percentage", sa.Numeric(precision=5, scale=2), nullable=False),
        sa.Column("minimum_amount", sa.Numeric(precision=18, scale=8), nullable=False, server_default="1.00000000"),
        sa.Column("maximum_amount", sa.Numeric(precision=18, scale=8), nullable=False, server_default="1000.00000000"),
        sa.Column("draw_policy", sa.String(length=32), nullable=False, server_default="REFUND_STAKE"),
        sa.Column("enabled", sa.Boolean(), nullable=False, server_default=sa.text("1")),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("asset_id", "market_type", "account_type", "expiry_duration", name="uq_contract_config"),
        **TABLE_KWARGS,
    )

    op.create_table(
        "trade_events",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("trade_id", sa.BigInteger(), nullable=False),
        sa.Column("event_type", sa.String(length=64), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("event_payload", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["trade_id"], ["trades.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_trade_events_trade_created", "trade_events", ["trade_id", "created_at"], unique=False)

    op.create_table(
        "demo_ledger",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("trade_id", sa.BigInteger(), nullable=True),
        sa.Column("transaction_type", sa.String(length=32), nullable=False),
        sa.Column("amount", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column("balance_before", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column("balance_after", sa.Numeric(precision=18, scale=8), nullable=False),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["trade_id"], ["trades.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_demo_ledger_account_created", "demo_ledger", ["account_id", "created_at"], unique=False)

    op.create_table(
        "settlement_jobs",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("trade_id", sa.BigInteger(), nullable=False),
        sa.Column("scheduled_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="PENDING"),
        sa.Column("attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("last_error", sa.String(length=512), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["trade_id"], ["trades.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("trade_id"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_settlement_jobs_status_sched", "settlement_jobs", ["status", "scheduled_at"], unique=False)


def downgrade() -> None:
    op.drop_index("ix_settlement_jobs_status_sched", table_name="settlement_jobs")
    op.drop_table("settlement_jobs")
    op.drop_index("ix_demo_ledger_account_created", table_name="demo_ledger")
    op.drop_table("demo_ledger")
    op.drop_index("ix_trade_events_trade_created", table_name="trade_events")
    op.drop_table("trade_events")
    op.drop_table("trade_contract_configs")
    op.drop_index("ix_trade_snapshots_trade", table_name="trade_price_snapshots")
    op.drop_table("trade_price_snapshots")
    op.drop_index("ix_trades_user_status", table_name="trades")
    op.drop_index("ix_trades_expiry_status", table_name="trades")
    op.drop_index("ix_trades_account_status", table_name="trades")
    op.drop_table("trades")
