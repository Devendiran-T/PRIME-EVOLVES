"""Data access repository for refresh, password-reset, and email-verification tokens."""

from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.models.auth import (
    EmailVerificationToken,
    PasswordResetToken,
    RefreshToken,
)


class AuthRepository:
    """Manages hashed opaque tokens for sessions, password resets, and email verification."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def create_refresh_token(
        self,
        *,
        user_id: int,
        token_hash: str,
        expires_at: datetime,
        device_info: str | None,
        ip_address: str | None,
        remember_me: bool,
    ) -> RefreshToken:
        record = RefreshToken(
            user_id=user_id,
            token_hash=token_hash,
            expires_at=expires_at,
            device_info=device_info,
            ip_address=ip_address,
            remember_me=remember_me,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_refresh_token_by_hash(self, token_hash: str) -> RefreshToken | None:
        stmt = select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        return self.db.scalar(stmt)

    def get_refresh_token_by_id(
        self, session_id: int, user_id: int
    ) -> RefreshToken | None:
        stmt = select(RefreshToken).where(
            RefreshToken.id == session_id, RefreshToken.user_id == user_id
        )
        return self.db.scalar(stmt)

    def list_active_sessions(self, user_id: int) -> list[RefreshToken]:
        now = datetime.now(timezone.utc)
        stmt = (
            select(RefreshToken)
            .where(
                RefreshToken.user_id == user_id,
                RefreshToken.revoked_at.is_(None),
                RefreshToken.expires_at > now,
            )
            .order_by(RefreshToken.created_at.desc())
        )
        return list(self.db.scalars(stmt).all())

    def revoke_all_user_sessions(self, user_id: int) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(RefreshToken)
            .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now)
        )
        self.db.execute(stmt)

    def invalidate_active_password_resets(self, user_id: int) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(PasswordResetToken)
            .where(
                PasswordResetToken.user_id == user_id,
                PasswordResetToken.used_at.is_(None),
                PasswordResetToken.invalidated_at.is_(None),
            )
            .values(invalidated_at=now)
        )
        self.db.execute(stmt)

    def create_password_reset_token(
        self, *, user_id: int, token_hash: str, expires_at: datetime
    ) -> PasswordResetToken:
        record = PasswordResetToken(
            user_id=user_id, token_hash=token_hash, expires_at=expires_at
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_password_reset_by_hash(self, token_hash: str) -> PasswordResetToken | None:
        stmt = select(PasswordResetToken).where(
            PasswordResetToken.token_hash == token_hash
        )
        return self.db.scalar(stmt)

    def invalidate_active_email_verifications(self, user_id: int) -> None:
        now = datetime.now(timezone.utc)
        stmt = (
            update(EmailVerificationToken)
            .where(
                EmailVerificationToken.user_id == user_id,
                EmailVerificationToken.used_at.is_(None),
                EmailVerificationToken.invalidated_at.is_(None),
            )
            .values(invalidated_at=now)
        )
        self.db.execute(stmt)

    def create_email_verification_token(
        self,
        *,
        user_id: int,
        token_hash: str,
        otp_hash: str | None,
        expires_at: datetime,
    ) -> EmailVerificationToken:
        record = EmailVerificationToken(
            user_id=user_id,
            token_hash=token_hash,
            otp_hash=otp_hash,
            expires_at=expires_at,
        )
        self.db.add(record)
        self.db.flush()
        return record

    def get_email_verification_by_hash(
        self, token_hash: str
    ) -> EmailVerificationToken | None:
        stmt = select(EmailVerificationToken).where(
            EmailVerificationToken.token_hash == token_hash
        )
        return self.db.scalar(stmt)

    def get_latest_active_email_verification(
        self, user_id: int
    ) -> EmailVerificationToken | None:
        stmt = (
            select(EmailVerificationToken)
            .where(
                EmailVerificationToken.user_id == user_id,
                EmailVerificationToken.used_at.is_(None),
                EmailVerificationToken.invalidated_at.is_(None),
            )
            .order_by(EmailVerificationToken.id.desc())
        )
        return self.db.scalar(stmt)

    def count_recent_email_verifications(
        self, user_id: int, since_dt: datetime
    ) -> int:
        stmt = select(func.count(EmailVerificationToken.id)).where(
            EmailVerificationToken.user_id == user_id,
            EmailVerificationToken.created_at >= since_dt,
        )
        return int(self.db.scalar(stmt) or 0)
