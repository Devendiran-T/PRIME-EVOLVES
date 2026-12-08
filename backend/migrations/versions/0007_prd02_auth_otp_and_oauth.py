"""Add OTP verification fields and token invalidation columns.

Revision ID: 0007_prd02_auth_otp_and_oauth
Revises: 0006_demo_wallet_tables
Create Date: 2026-12-08 12:00:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0007_prd02_auth_otp_and_oauth"
down_revision: Union[str, None] = "0006_demo_wallet_tables"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "password_reset_tokens",
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.add_column(
        "email_verification_tokens",
        sa.Column("otp_hash", sa.String(length=128), nullable=True),
    )
    op.add_column(
        "email_verification_tokens",
        sa.Column("attempt_count", sa.Integer(), nullable=False, server_default="0"),
    )
    op.add_column(
        "email_verification_tokens",
        sa.Column("invalidated_at", sa.DateTime(timezone=True), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("email_verification_tokens", "invalidated_at")
    op.drop_column("email_verification_tokens", "attempt_count")
    op.drop_column("email_verification_tokens", "otp_hash")
    op.drop_column("password_reset_tokens", "invalidated_at")
