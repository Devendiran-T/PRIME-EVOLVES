"""Fix SQLite autoincrement primary keys on chart analysis tables.

Revision ID: 0013_fix_sqlite_chart_pk_autoincrement
Revises: 0012_prd07_chart_layouts
Create Date: 2026-12-08 14:25:00.000000
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0013_fix_sqlite_chart_pk_autoincrement"
down_revision: Union[str, None] = "0012_prd07_chart_layouts"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

CHART_TABLES = (
    "user_chart_preferences",
    "user_indicator_settings",
    "user_chart_drawings",
    "user_chart_templates",
)


def upgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        return

    for table_name in CHART_TABLES:
        with op.batch_alter_table(table_name, recreate="always") as batch_op:
            batch_op.alter_column(
                "id",
                existing_type=sa.BigInteger(),
                type_=sa.Integer(),
                existing_nullable=False,
                autoincrement=True,
            )


def downgrade() -> None:
    bind = op.get_bind()
    if bind.dialect.name != "sqlite":
        return

    for table_name in CHART_TABLES:
        with op.batch_alter_table(table_name, recreate="always") as batch_op:
            batch_op.alter_column(
                "id",
                existing_type=sa.Integer(),
                type_=sa.BigInteger(),
                existing_nullable=False,
                autoincrement=True,
            )
