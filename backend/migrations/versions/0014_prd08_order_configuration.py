"""Add demo_order_requests table for PRD 08 order configuration and demo handoff.

Revision ID: 0014_prd08_order_configuration
Revises: 0013_fix_sqlite_chart_pk_autoincrement
Create Date: 2026-12-08 14:40:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0014_prd08_order_configuration"
down_revision: Union[str, None] = "0013_fix_sqlite_chart_pk_autoincrement"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "demo_order_requests",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "user_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "account_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("accounts.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "asset_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("assets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("market_mode", sa.String(16), nullable=False),
        sa.Column("direction", sa.String(8), nullable=False),
        sa.Column("amount", sa.Numeric(18, 8), nullable=False),
        sa.Column("expiry_seconds", sa.Integer(), nullable=False),
        sa.Column("reference_price", sa.Numeric(18, 10), nullable=False),
        sa.Column("payout_percentage", sa.Numeric(5, 2), nullable=False),
        sa.Column("potential_profit", sa.Numeric(18, 8), nullable=False),
        sa.Column("potential_return", sa.Numeric(18, 8), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column(
            "status",
            sa.String(32),
            nullable=False,
            server_default="HANDED_OFF",
        ),
        sa.Column(
            "trade_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("trades.id", ondelete="RESTRICT"),
            nullable=True,
        ),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.func.now(),
            nullable=False,
        ),
        sa.UniqueConstraint(
            "account_id",
            "idempotency_key",
            name="uq_demo_order_req_account_idempotency",
        ),
    )
    op.create_index(
        "ix_demo_order_requests_user",
        "demo_order_requests",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_demo_order_requests_user", table_name="demo_order_requests")
    op.drop_table("demo_order_requests")
