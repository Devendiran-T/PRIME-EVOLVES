"""PRD 17 Admin RBAC, MFA, tamper-evident audit logs, and operational feature flags."""

from datetime import datetime
from typing import Any

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, PKType, TimestampMixin


class AdminRole(Base, TimestampMixin):
    """Granular administrative role definition."""

    __tablename__ = "admin_roles"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    role_code: Mapped[str] = mapped_column(String(48), unique=True, nullable=False)
    role_name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    is_system: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    permissions: Mapped[list["AdminRolePermission"]] = relationship(
        back_populates="role", cascade="all, delete-orphan"
    )


class AdminPermission(Base):
    """Granular permission key (e.g. users.suspend, withdrawals.review)."""

    __tablename__ = "admin_permissions"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    permission_code: Mapped[str] = mapped_column(
        String(64), unique=True, nullable=False
    )
    description: Mapped[str] = mapped_column(String(255), nullable=False, default="")


class AdminRolePermission(Base):
    """Many-to-many mapping between AdminRole and AdminPermission."""

    __tablename__ = "admin_role_permissions"
    __table_args__ = (
        UniqueConstraint("role_id", "permission_id", name="uq_admin_role_perm"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    role_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("admin_roles.id", ondelete="CASCADE"), nullable=False
    )
    permission_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("admin_permissions.id", ondelete="CASCADE"), nullable=False
    )

    role: Mapped["AdminRole"] = relationship(back_populates="permissions")
    permission: Mapped["AdminPermission"] = relationship()


class AdminUserRole(Base):
    """Assigns a granular AdminRole to a platform User."""

    __tablename__ = "admin_user_roles"
    __table_args__ = (
        UniqueConstraint("user_id", "role_id", name="uq_admin_user_role"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    role_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("admin_roles.id", ondelete="CASCADE"), nullable=False
    )
    assigned_by: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )

    role: Mapped["AdminRole"] = relationship()


class AdminMfaSetting(Base, TimestampMixin):
    """Per-admin MFA state and failed login lockout tracking."""

    __tablename__ = "admin_mfa_settings"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, unique=True
    )
    mfa_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    totp_secret_hash: Mapped[str | None] = mapped_column(String(128), nullable=True)
    failed_attempts: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    locked_until: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    last_verified_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class AdminAuditLog(Base):
    """Append-only tamper-evident administrative audit record."""

    __tablename__ = "admin_audit_logs"
    __table_args__ = (
        Index("ix_admin_audit_actor_created", "actor_user_id", "created_at"),
        Index("ix_admin_audit_target", "target_entity", "target_id"),
        Base.__table_args__,
    )

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    audit_reference: Mapped[str] = mapped_column(
        String(48), unique=True, nullable=False
    )
    actor_user_id: Mapped[int] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    role_name: Mapped[str] = mapped_column(String(64), nullable=False)
    action: Mapped[str] = mapped_column(String(80), nullable=False)
    target_entity: Mapped[str] = mapped_column(String(64), nullable=False)
    target_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    previous_value: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    new_value: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )


class OperationalFeatureFlag(Base, TimestampMixin):
    """Backend-enforced feature flag (never bypasses real-money legal gates)."""

    __tablename__ = "operational_feature_flags"
    __table_args__ = (Base.__table_args__,)

    id: Mapped[int] = mapped_column(PKType, primary_key=True, autoincrement=True)
    flag_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    is_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    description: Mapped[str] = mapped_column(String(300), nullable=False, default="")
    updated_by: Mapped[int | None] = mapped_column(
        PKType, ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )
