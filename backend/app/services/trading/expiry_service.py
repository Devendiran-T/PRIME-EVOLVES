"""Persistent expiry job scheduling service."""

from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.models.trading import SettlementJob, Trade


class ExpiryService:
    """Schedules persistent settlement jobs for accepted trades."""

    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def compute_expiry_timestamp(entry_time: datetime, duration_seconds: int) -> datetime:
        base = entry_time if entry_time.tzinfo else entry_time.replace(tzinfo=timezone.utc)
        return base + timedelta(seconds=duration_seconds)

    def schedule_settlement(self, trade: Trade) -> SettlementJob:
        job = SettlementJob(
            trade_id=trade.id,
            scheduled_at=trade.expiry_timestamp,
            status="PENDING",
            attempts=0,
        )
        self.db.add(job)
        self.db.flush()
        return job
