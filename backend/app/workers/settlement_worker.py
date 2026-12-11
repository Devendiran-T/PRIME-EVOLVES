"""Background settlement worker that recovers and settles expired trades."""

import asyncio
from contextlib import suppress

from app.core.database import get_session_factory
from app.core.logging import get_logger
from app.services.trading.settlement_service import SettlementService

logger = get_logger(__name__)


class SettlementWorker:
    """AsyncIO background loop for persistent expiry job recovery and settlement."""

    def __init__(self, poll_interval_sec: float = 0.25) -> None:
        self.poll_interval_sec = poll_interval_sec
        self._task: asyncio.Task[None] | None = None
        self._running = False

    def start(self) -> None:
        if self._task is not None and not self._task.done():
            return
        self._running = True
        self._task = asyncio.create_task(self._run_loop(), name="settlement-worker")
        logger.info("Settlement worker started (poll=%.1fs)", self.poll_interval_sec)

    async def stop(self) -> None:
        self._running = False
        if self._task is not None:
            self._task.cancel()
            with suppress(asyncio.CancelledError):
                await self._task
            self._task = None
        logger.info("Settlement worker stopped")

    async def _run_loop(self) -> None:
        session_factory = get_session_factory()
        consecutive_errors = 0
        while self._running:
            db = session_factory()
            try:
                settled = await SettlementService(db).process_due_jobs()
                consecutive_errors = 0
                if settled > 0:
                    logger.info("Settlement worker processed %d due job(s)", settled)
            except Exception as exc:  # noqa: BLE001
                consecutive_errors += 1
                logger.exception("Settlement worker iteration failed: %s", exc)
            finally:
                db.close()
            sleep_sec = (
                min(self.poll_interval_sec * (2**consecutive_errors), 8.0)
                if consecutive_errors > 0
                else self.poll_interval_sec
            )
            await asyncio.sleep(sleep_sec)


settlement_worker = SettlementWorker()
