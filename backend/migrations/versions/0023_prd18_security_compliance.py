"""PRD 18 security, compliance approval gates, and user privacy requests.

Revision ID: 0023_prd18_security_compliance
Revises: 0022_prd17_admin_operations
Create Date: 2026-12-08
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0023_prd18_security_compliance"
down_revision: Union[str, Sequence[str], None] = "0022_prd17_admin_operations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "compliance_approval_gates",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("gate_code", sa.String(length=64), nullable=False),
        sa.Column("gate_name", sa.String(length=160), nullable=False),
        sa.Column("approval_status", sa.String(length=32), nullable=False, server_default="DISABLED"),
        sa.Column("is_approved", sa.Boolean(), nullable=False, server_default=sa.text("0")),
        sa.Column("approval_authority", sa.String(length=160), nullable=False),
        sa.Column("jurisdiction", sa.String(length=120), nullable=False),
        sa.Column("effective_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("review_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evidence_reference", sa.String(length=160), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("gate_code"),
    )
    op.create_index("ix_compliance_gates_status", "compliance_approval_gates", ["approval_status"])

    op.create_table(
        "compliance_gate_audits",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("gate_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("action", sa.String(length=64), nullable=False),
        sa.Column("actor_reference", sa.String(length=120), nullable=False),
        sa.Column("previous_status", sa.String(length=32), nullable=True),
        sa.Column("new_status", sa.String(length=32), nullable=False),
        sa.Column("evidence_reference", sa.String(length=160), nullable=True),
        sa.Column("details", sa.JSON(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["gate_id"], ["compliance_approval_gates.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_compliance_gate_audits_gate_created",
        "compliance_gate_audits",
        ["gate_id", "created_at"],
    )

    op.create_table(
        "user_privacy_requests",
        sa.Column("id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), autoincrement=True, nullable=False),
        sa.Column("request_reference", sa.String(length=48), nullable=False),
        sa.Column("user_id", sa.BigInteger().with_variant(sa.Integer(), "sqlite"), nullable=False),
        sa.Column("request_type", sa.String(length=32), nullable=False),
        sa.Column("status", sa.String(length=32), nullable=False, server_default="RECORDED"),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("request_reference"),
    )
    op.create_index("ix_privacy_requests_user_id", "user_privacy_requests", ["user_id"])
    op.create_index(
        "ix_privacy_requests_user_created",
        "user_privacy_requests",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_table("user_privacy_requests")
    op.drop_table("compliance_gate_audits")
    op.drop_table("compliance_approval_gates")
