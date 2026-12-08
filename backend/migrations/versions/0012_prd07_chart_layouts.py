"""Add user_chart_layouts table for PRD 07 full chart layout persistence.

Revision ID: 0012_prd07_chart_layouts
Revises: 0011_prd06_chart_preferences
Create Date: 2026-12-08 14:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0012_prd07_chart_layouts"
down_revision: Union[str, None] = "0011_prd06_chart_preferences"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "user_chart_layouts",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), primary_key=True, autoincrement=True),
        sa.Column("user_id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("layout_name", sa.String(120), nullable=False),
        sa.Column("asset_id", sa.BigInteger().with_variant(sa.Integer, "sqlite"), sa.ForeignKey("assets.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("market_type", sa.String(16), nullable=False),
        sa.Column("timeframe", sa.String(16), nullable=False),
        sa.Column("layout_config_json", sa.JSON(), nullable=False),
        sa.Column("is_default", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_user_layouts_scope",
        "user_chart_layouts",
        ["user_id", "asset_id", "market_type"],
    )


def downgrade() -> None:
    op.drop_index("ix_user_layouts_scope", table_name="user_chart_layouts")
    op.drop_table("user_chart_layouts")
