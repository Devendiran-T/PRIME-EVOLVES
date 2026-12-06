"""Demo wallets, immutable wallet transactions, adjustments, and reset history tables.

Revision ID: 0006_demo_wallet_tables
Revises: 0005_chart_analysis_persistence
Create Date: 2026-12-06 14:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from app.models.base import PKType

revision: str = "0006_demo_wallet_tables"
down_revision: Union[str, None] = "0005_chart_analysis_persistence"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE_KWARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
}


def upgrade() -> None:
    op.create_table(
        "demo_wallets",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("user_id", sa.BigInteger(), nullable=False),
        sa.Column("account_id", sa.BigInteger(), nullable=False),
        sa.Column("currency", sa.String(length=16), nullable=False, server_default="USD"),
        sa.Column("initial_balance", sa.Numeric(18, 8), nullable=False, server_default="0.00000000"),
        sa.Column("current_balance", sa.Numeric(18, 8), nullable=False, server_default="0.00000000"),
        sa.Column("available_balance", sa.Numeric(18, 8), nullable=False, server_default="0.00000000"),
        sa.Column("reserved_balance", sa.Numeric(18, 8), nullable=False, server_default="0.00000000"),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="ACTIVE"),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["account_id"], ["accounts.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("account_id"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_demo_wallets_user_status", "demo_wallets", ["user_id", "status"])

    op.create_table(
        "demo_wallet_transactions",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("wallet_id", sa.BigInteger(), nullable=False),
        sa.Column("transaction_reference", sa.String(length=64), nullable=False),
        sa.Column("transaction_type", sa.String(length=48), nullable=False),
        sa.Column("amount", sa.Numeric(18, 8), nullable=False),
        sa.Column("previous_balance", sa.Numeric(18, 8), nullable=False),
        sa.Column("new_balance", sa.Numeric(18, 8), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="COMPLETED"),
        sa.Column("related_trade_id", sa.BigInteger(), nullable=True),
        sa.Column("description", sa.String(length=255), nullable=False),
        sa.Column("metadata_json", sa.JSON(), nullable=True),
        sa.Column("idempotency_key", sa.String(length=128), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["wallet_id"], ["demo_wallets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["related_trade_id"], ["trades.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("transaction_reference"),
        sa.UniqueConstraint("idempotency_key"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_wallet_tx_wallet_created", "demo_wallet_transactions", ["wallet_id", "created_at"])
    op.create_index("ix_wallet_tx_type_status", "demo_wallet_transactions", ["transaction_type", "status"])
    op.create_index("ix_wallet_tx_trade", "demo_wallet_transactions", ["related_trade_id"])

    op.create_table(
        "demo_wallet_adjustments",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("wallet_id", sa.BigInteger(), nullable=False),
        sa.Column("adjustment_reference", sa.String(length=64), nullable=False),
        sa.Column("adjustment_type", sa.String(length=32), nullable=False),
        sa.Column("amount", sa.Numeric(18, 8), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("performed_by", sa.BigInteger(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["wallet_id"], ["demo_wallets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["performed_by"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("adjustment_reference"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_wallet_adj_wallet_created", "demo_wallet_adjustments", ["wallet_id", "created_at"])

    op.create_table(
        "demo_wallet_reset_history",
        sa.Column("id", PKType, autoincrement=True, nullable=False),
        sa.Column("wallet_id", sa.BigInteger(), nullable=False),
        sa.Column("previous_balance", sa.Numeric(18, 8), nullable=False),
        sa.Column("reset_balance", sa.Numeric(18, 8), nullable=False),
        sa.Column("reason", sa.String(length=255), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["wallet_id"], ["demo_wallets.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        **TABLE_KWARGS,
    )
    op.create_index("ix_wallet_reset_wallet_created", "demo_wallet_reset_history", ["wallet_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_wallet_reset_wallet_created", table_name="demo_wallet_reset_history")
    op.drop_table("demo_wallet_reset_history")
    op.drop_index("ix_wallet_adj_wallet_created", table_name="demo_wallet_adjustments")
    op.drop_table("demo_wallet_adjustments")
    op.drop_index("ix_wallet_tx_trade", table_name="demo_wallet_transactions")
    op.drop_index("ix_wallet_tx_type_status", table_name="demo_wallet_transactions")
    op.drop_index("ix_wallet_tx_wallet_created", table_name="demo_wallet_transactions")
    op.drop_table("demo_wallet_transactions")
    op.drop_index("ix_demo_wallets_user_status", table_name="demo_wallets")
    op.drop_table("demo_wallets")
