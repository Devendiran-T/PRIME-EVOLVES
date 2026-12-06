"""Append-only audit logging repository."""

from typing import Any

from sqlalchemy.orm import Session

from app.models.system import AuditLog


class AuditRepository:
    """Records security, account, and administrative events."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def log(
        self,
        *,
        actor_user_id: int | None,
        action: str,
        resource_type: str,
        resource_id: str | None = None,
        ip_address: str | None = None,
        user_agent: str | None = None,
        details: dict[str, Any] | None = None,
        status: str = "SUCCESS",
    ) -> AuditLog:
        entry = AuditLog(
            actor_user_id=actor_user_id,
            action=action,
            resource_type=resource_type,
            resource_id=resource_id,
            ip_address=ip_address,
            user_agent=user_agent,
            details=details,
            status=status,
        )
        self.db.add(entry)
        self.db.flush()
        return entry
