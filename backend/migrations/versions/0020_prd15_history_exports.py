"""PRD 15 history export jobs table."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0020_prd15_history_exports"
down_revision: str | None = "0019_prd14_bonuses_promotions"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PK = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    op.create_table(
        "history_export_jobs",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("job_reference", sa.String(length=48), nullable=False),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("export_type", sa.String(length=32), nullable=False),
        sa.Column("file_format", sa.String(length=16), nullable=False),
        sa.Column("filter_configuration", sa.JSON(), nullable=False),
        sa.Column("job_status", sa.String(length=24), nullable=False, server_default="READY"),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("job_reference", name="uq_history_export_jobs_ref"),
    )
    op.create_index("ix_history_export_jobs_user_id", "history_export_jobs", ["user_id"])
    op.create_index("ix_history_export_jobs_user_created", "history_export_jobs", ["user_id", "created_at"])


def downgrade() -> None:
    op.drop_index("ix_history_export_jobs_user_created", table_name="history_export_jobs")
    op.drop_index("ix_history_export_jobs_user_id", table_name="history_export_jobs")
    op.drop_table("history_export_jobs")
