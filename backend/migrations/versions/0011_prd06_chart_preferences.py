"""Extend user_chart_preferences for PRD 06 appearance, timezone, and layout persistence.

Revision ID: 0011_prd06_chart_preferences
Revises: 0010_prd05_asset_explorer
Create Date: 2026-12-08 13:10:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0011_prd06_chart_preferences"
down_revision: Union[str, None] = "0010_prd05_asset_explorer"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column("user_chart_preferences", sa.Column("selected_asset_id", sa.BigInteger(), nullable=True))
    op.add_column("user_chart_preferences", sa.Column("selected_market_type", sa.String(16), nullable=True))
    op.add_column(
        "user_chart_preferences",
        sa.Column("display_timezone", sa.String(64), nullable=False, server_default="UTC"),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("show_grid", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("show_crosshair", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("show_price_scale", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("show_time_scale", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("show_last_price_line", sa.Boolean(), nullable=False, server_default=sa.true()),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("up_color", sa.String(24), nullable=False, server_default="#20C997"),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("down_color", sa.String(24), nullable=False, server_default="#F05D5E"),
    )
    op.add_column(
        "user_chart_preferences",
        sa.Column("background_color", sa.String(24), nullable=False, server_default="#050505"),
    )


def downgrade() -> None:
    op.drop_column("user_chart_preferences", "background_color")
    op.drop_column("user_chart_preferences", "down_color")
    op.drop_column("user_chart_preferences", "up_color")
    op.drop_column("user_chart_preferences", "show_last_price_line")
    op.drop_column("user_chart_preferences", "show_time_scale")
    op.drop_column("user_chart_preferences", "show_price_scale")
    op.drop_column("user_chart_preferences", "show_crosshair")
    op.drop_column("user_chart_preferences", "show_grid")
    op.drop_column("user_chart_preferences", "display_timezone")
    op.drop_column("user_chart_preferences", "selected_market_type")
    op.drop_column("user_chart_preferences", "selected_asset_id")
