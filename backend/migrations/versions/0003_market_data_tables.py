"""Market quotes, candles, and provider status tables.

Revision ID: 0003_market_data_tables
Revises: 0002_auth_users_accounts
Create Date: 2026-12-06 10:15:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_market_data_tables"
down_revision: Union[str, None] = "0002_auth_users_accounts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TABLE_KWARGS = {
    "mysql_engine": "InnoDB",
    "mysql_charset": "utf8mb4",
    "mysql_collate": "utf8mb4_unicode_ci",
}


def upgrade() -> None:
    op.create_table(
        "market_quotes",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("asset_id", sa.BigInteger(), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("provider_id", sa.BigInteger(), nullable=False),
        sa.Column("price", sa.Numeric(precision=18, scale=10), nullable=False),
        sa.Column("bid", sa.Numeric(precision=18, scale=10), nullable=True),
        sa.Column("ask", sa.Numeric(precision=18, scale=10), nullable=True),
        sa.Column("provider_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("received_at", sa.DateTime(timezone=True), nullable=False),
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
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["provider_id"], ["market_providers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        **TABLE_KWARGS,
    )
    op.create_index(
        "ix_market_quotes_asset_type_ts",
        "market_quotes",
        ["asset_id", "market_type", "provider_timestamp"],
        unique=False,
    )

    op.create_table(
        "market_candles",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("asset_id", sa.BigInteger(), nullable=False),
        sa.Column("market_type", sa.String(length=16), nullable=False),
        sa.Column("provider_id", sa.BigInteger(), nullable=False),
        sa.Column("timeframe", sa.String(length=16), nullable=False),
        sa.Column("open", sa.Numeric(precision=18, scale=10), nullable=False),
        sa.Column("high", sa.Numeric(precision=18, scale=10), nullable=False),
        sa.Column("low", sa.Numeric(precision=18, scale=10), nullable=False),
        sa.Column("close", sa.Numeric(precision=18, scale=10), nullable=False),
        sa.Column("volume", sa.Numeric(precision=24, scale=8), nullable=True),
        sa.Column("candle_timestamp", sa.DateTime(timezone=True), nullable=False),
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
        sa.ForeignKeyConstraint(["asset_id"], ["assets.id"], ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["provider_id"], ["market_providers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "asset_id",
            "market_type",
            "provider_id",
            "timeframe",
            "candle_timestamp",
            name="uq_market_candles_unique",
        ),
        **TABLE_KWARGS,
    )
    op.create_index(
        "ix_market_candles_lookup",
        "market_candles",
        ["asset_id", "market_type", "timeframe", "candle_timestamp"],
        unique=False,
    )

    op.create_table(
        "provider_status",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("provider_id", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="DISCONNECTED"),
        sa.Column("last_connected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_update_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.String(length=512), nullable=True),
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
        sa.ForeignKeyConstraint(["provider_id"], ["market_providers.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_id"),
        **TABLE_KWARGS,
    )


def downgrade() -> None:
    op.drop_table("provider_status")
    op.drop_index("ix_market_candles_lookup", table_name="market_candles")
    op.drop_table("market_candles")
    op.drop_index("ix_market_quotes_asset_type_ts", table_name="market_quotes")
    op.drop_table("market_quotes")
