"""Add sort_order to user_favorite_assets for persisted watchlist ordering.

Revision ID: 0009_prd04_favorite_sort_order
Revises: 0008_prd03_profile_and_kyc
Create Date: 2026-12-08 12:35:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0009_prd04_favorite_sort_order"
down_revision: Union[str, None] = "0008_prd03_profile_and_kyc"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "user_favorite_assets",
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("user_favorite_assets", "sort_order")
