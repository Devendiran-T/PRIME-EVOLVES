"""Persistent expiry job scheduling service."""

import math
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

    @staticmethod
    def compute_clock_expiry(
        entry_time: datetime, duration_seconds: int = 60
    ) -> tuple[datetime, str, int]:
        """Compute clock-based fixed expiry from server UTC entry time.

        - 60s (1m mode):
          Window A (HH:MM:00 - HH:MM:29): expires at HH:MM+1:00.
          Window B (HH:MM:30 - HH:MM:59): expires at HH:MM+2:00.
        - 120s (2m mode) / 300s (5m mode):
          Configurable bucketed clock rules (step_minutes, min_lead_seconds):
          Window A when remaining time to next bucket boundary >= min_lead_seconds;
          Window B rolls forward by one additional bucket when < min_lead_seconds.
        """
        base = (
            entry_time.astimezone(timezone.utc)
            if entry_time.tzinfo
            else entry_time.replace(tzinfo=timezone.utc)
        )
        minute_start = base.replace(second=0, microsecond=0)

        if duration_seconds == 60 or duration_seconds not in {120, 300}:
            if base.second < 30:
                window = "WINDOW_A"
                expiry = minute_start + timedelta(minutes=1)
            else:
                window = "WINDOW_B"
                expiry = minute_start + timedelta(minutes=2)
        else:
            step_minutes, min_lead_seconds = (
                (2, 60) if duration_seconds == 120 else (5, 150)
            )
            bucket_minute = (base.minute // step_minutes) * step_minutes
            bucket_start = minute_start.replace(minute=bucket_minute)
            next_boundary = bucket_start + timedelta(minutes=step_minutes)
            remaining = (next_boundary - base).total_seconds()
            if remaining >= min_lead_seconds:
                window = "WINDOW_A"
                expiry = next_boundary
            else:
                window = "WINDOW_B"
                expiry = next_boundary + timedelta(minutes=step_minutes)

        effective_duration = max(1, math.ceil((expiry - base).total_seconds()))
        return expiry, window, effective_duration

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
