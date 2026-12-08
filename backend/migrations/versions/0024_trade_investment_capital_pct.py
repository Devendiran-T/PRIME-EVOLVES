"""PRD 19 trade capital percentage, potential profit, and expected return columns.

Revision ID: 0024_trade_investment_capital_pct
Revises: 0023_prd18_security_compliance
Create Date: 2026-12-08
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0024_trade_investment_capital_pct"
down_revision: Union[str, Sequence[str], None] = "0023_prd18_security_compliance"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "trades",
        sa.Column("capital_percentage", sa.Numeric(precision=7, scale=4), nullable=True),
    )
    op.add_column(
        "trades",
        sa.Column("potential_profit", sa.Numeric(precision=18, scale=8), nullable=True),
    )
    op.add_column(
        "trades",
        sa.Column("expected_return", sa.Numeric(precision=18, scale=8), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("trades", "expected_return")
    op.drop_column("trades", "potential_profit")
    op.drop_column("trades", "capital_percentage")
