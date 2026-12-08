"""Add PRD 05 asset metadata, provider configuration reference, and favorite market_type.

Revision ID: 0010_prd05_asset_explorer
Revises: 0009_prd04_favorite_sort_order
Create Date: 2026-12-08 12:50:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0010_prd05_asset_explorer"
down_revision: Union[str, None] = "0009_prd04_favorite_sort_order"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "market_providers",
        sa.Column("provider_type", sa.String(32), nullable=False, server_default="API"),
    )
    op.add_column(
        "market_providers",
        sa.Column("configuration_reference", sa.String(120), nullable=True),
    )

    op.add_column("assets", sa.Column("exchange", sa.String(64), nullable=True))
    op.add_column("assets", sa.Column("instrument_type", sa.String(32), nullable=True))
    op.add_column("assets", sa.Column("price_unit", sa.String(32), nullable=True))

    op.add_column(
        "user_favorite_assets",
        sa.Column("market_type", sa.String(16), nullable=False, server_default="LIVE"),
    )
    op.create_index(
        "ix_user_favorite_assets_user_market",
        "user_favorite_assets",
        ["user_id", "market_type"],
    )


def downgrade() -> None:
    op.drop_index("ix_user_favorite_assets_user_market", table_name="user_favorite_assets")
    op.drop_column("user_favorite_assets", "market_type")

    op.drop_column("assets", "price_unit")
    op.drop_column("assets", "instrument_type")
    op.drop_column("assets", "exchange")

    op.drop_column("market_providers", "configuration_reference")
    op.drop_column("market_providers", "provider_type")
