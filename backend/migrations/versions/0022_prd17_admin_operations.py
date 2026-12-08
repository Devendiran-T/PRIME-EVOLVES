"""PRD 17 admin RBAC, MFA, audit logs, and operational feature flags tables."""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0022_prd17_admin_operations"
down_revision: str | None = "0021_prd16_notifications_support"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

PK = sa.BigInteger().with_variant(sa.Integer, "sqlite")


def upgrade() -> None:
    op.create_table(
        "admin_roles",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("role_code", sa.String(length=48), nullable=False),
        sa.Column("role_name", sa.String(length=120), nullable=False),
        sa.Column("description", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("is_system", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("role_code", name="uq_admin_roles_code"),
    )

    op.create_table(
        "admin_permissions",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("permission_code", sa.String(length=64), nullable=False),
        sa.Column("description", sa.String(length=255), nullable=False, server_default=""),
        sa.UniqueConstraint("permission_code", name="uq_admin_permissions_code"),
    )

    op.create_table(
        "admin_role_permissions",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("role_id", PK, sa.ForeignKey("admin_roles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("permission_id", PK, sa.ForeignKey("admin_permissions.id", ondelete="CASCADE"), nullable=False),
        sa.UniqueConstraint("role_id", "permission_id", name="uq_admin_role_perm"),
    )

    op.create_table(
        "admin_user_roles",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("role_id", PK, sa.ForeignKey("admin_roles.id", ondelete="CASCADE"), nullable=False),
        sa.Column("assigned_by", PK, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("user_id", "role_id", name="uq_admin_user_role"),
    )
    op.create_index("ix_admin_user_roles_user_id", "admin_user_roles", ["user_id"])

    op.create_table(
        "admin_mfa_settings",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("user_id", PK, sa.ForeignKey("users.id", ondelete="CASCADE"), nullable=False),
        sa.Column("mfa_enabled", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("totp_secret_hash", sa.String(length=128), nullable=True),
        sa.Column("failed_attempts", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("locked_until", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", name="uq_admin_mfa_user_id"),
    )

    op.create_table(
        "admin_audit_logs",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("audit_reference", sa.String(length=48), nullable=False),
        sa.Column("actor_user_id", PK, sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("role_name", sa.String(length=64), nullable=False),
        sa.Column("action", sa.String(length=80), nullable=False),
        sa.Column("target_entity", sa.String(length=64), nullable=False),
        sa.Column("target_id", sa.String(length=64), nullable=True),
        sa.Column("previous_value", sa.JSON(), nullable=True),
        sa.Column("new_value", sa.JSON(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=True),
        sa.Column("ip_address", sa.String(length=64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("audit_reference", name="uq_admin_audit_ref"),
    )
    op.create_index("ix_admin_audit_actor_created", "admin_audit_logs", ["actor_user_id", "created_at"])
    op.create_index("ix_admin_audit_target", "admin_audit_logs", ["target_entity", "target_id"])

    op.create_table(
        "operational_feature_flags",
        sa.Column("id", PK, primary_key=True, autoincrement=True),
        sa.Column("flag_key", sa.String(length=64), nullable=False),
        sa.Column("is_enabled", sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column("description", sa.String(length=300), nullable=False, server_default=""),
        sa.Column("updated_by", PK, sa.ForeignKey("users.id", ondelete="SET NULL"), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("flag_key", name="uq_op_feature_flags_key"),
    )


def downgrade() -> None:
    op.drop_table("operational_feature_flags")
    op.drop_index("ix_admin_audit_target", table_name="admin_audit_logs")
    op.drop_index("ix_admin_audit_actor_created", table_name="admin_audit_logs")
    op.drop_table("admin_audit_logs")
    op.drop_table("admin_mfa_settings")
    op.drop_index("ix_admin_user_roles_user_id", table_name="admin_user_roles")
    op.drop_table("admin_user_roles")
    op.drop_table("admin_role_permissions")
    op.drop_table("admin_permissions")
    op.drop_table("admin_roles")
