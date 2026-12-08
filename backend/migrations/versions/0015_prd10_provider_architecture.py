"""Add PRD 10 provider metadata, health logs, paper order requests, and execution events.

Revision ID: 0015_prd10_provider_architecture
Revises: 0014_prd08_order_configuration
Create Date: 2026-12-08 15:20:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0015_prd10_provider_architecture"
down_revision: Union[str, None] = "0014_prd08_order_configuration"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "market_providers",
        sa.Column("environment", sa.String(16), nullable=False, server_default="SANDBOX"),
    )
    op.add_column(
        "market_providers",
        sa.Column("api_base_url", sa.String(255), nullable=True),
    )
    op.add_column(
        "market_providers",
        sa.Column("ws_endpoint", sa.String(255), nullable=True),
    )
    op.add_column(
        "market_providers",
        sa.Column("auth_type", sa.String(32), nullable=False, server_default="API_KEY"),
    )
    op.add_column(
        "market_providers",
        sa.Column("execution_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    op.add_column(
        "provider_assets",
        sa.Column("exchange", sa.String(64), nullable=True),
    )
    op.add_column(
        "provider_assets",
        sa.Column("price_precision", sa.Integer(), nullable=False, server_default="5"),
    )

    op.create_table(
        "provider_health_logs",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "provider_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("market_providers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("service_type", sa.String(32), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("latency_ms", sa.Integer(), nullable=True),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("message", sa.String(512), nullable=True),
        sa.Column("checked_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_provider_health_logs_provider_ts",
        "provider_health_logs",
        ["provider_id", "checked_at"],
    )

    op.create_table(
        "provider_order_requests",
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
            "provider_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("market_providers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column(
            "asset_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("assets.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("environment", sa.String(16), nullable=False, server_default="PAPER"),
        sa.Column("market_mode", sa.String(16), nullable=False),
        sa.Column("order_type", sa.String(32), nullable=False, server_default="MARKET"),
        sa.Column("direction", sa.String(8), nullable=False),
        sa.Column("amount", sa.Numeric(18, 8), nullable=False),
        sa.Column("expiry_seconds", sa.Integer(), nullable=True),
        sa.Column("order_payload", sa.JSON(), nullable=False),
        sa.Column("idempotency_key", sa.String(128), nullable=False),
        sa.Column("provider_order_id", sa.String(128), nullable=True),
        sa.Column("status", sa.String(32), nullable=False, server_default="CREATED"),
        sa.Column("error_code", sa.String(64), nullable=True),
        sa.Column("error_message", sa.String(512), nullable=True),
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
            "user_id", "idempotency_key", name="uq_provider_order_user_idem"
        ),
    )
    op.create_index(
        "ix_provider_order_requests_user",
        "provider_order_requests",
        ["user_id", "created_at"],
    )

    op.create_table(
        "provider_execution_events",
        sa.Column(
            "id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            primary_key=True,
            autoincrement=True,
        ),
        sa.Column(
            "order_request_id",
            sa.BigInteger().with_variant(sa.Integer, "sqlite"),
            sa.ForeignKey("provider_order_requests.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        sa.Column("provider_event_id", sa.String(128), nullable=True),
        sa.Column("event_type", sa.String(64), nullable=False),
        sa.Column("previous_status", sa.String(32), nullable=True),
        sa.Column("new_status", sa.String(32), nullable=False),
        sa.Column("event_payload", sa.JSON(), nullable=True),
        sa.Column("event_timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index(
        "ix_provider_exec_events_order",
        "provider_execution_events",
        ["order_request_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_provider_exec_events_order", table_name="provider_execution_events")
    op.drop_table("provider_execution_events")
    op.drop_index("ix_provider_order_requests_user", table_name="provider_order_requests")
    op.drop_table("provider_order_requests")
    op.drop_index("ix_provider_health_logs_provider_ts", table_name="provider_health_logs")
    op.drop_table("provider_health_logs")
    op.drop_column("provider_assets", "price_precision")
    op.drop_column("provider_assets", "exchange")
    op.drop_column("market_providers", "execution_enabled")
    op.drop_column("market_providers", "auth_type")
    op.drop_column("market_providers", "ws_endpoint")
    op.drop_column("market_providers", "api_base_url")
    op.drop_column("market_providers", "environment")
