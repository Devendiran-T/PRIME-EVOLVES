"""Idempotent settlement engine and persistent job processor."""

import asyncio
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.logging import get_logger
from app.models.market import Asset
from app.models.trading import SettlementJob, Trade, TradePriceSnapshot
from app.schemas.market_data import QuoteOut
from app.services.market_data.market_data_service import MarketDataService
from app.services.trading.demo_balance_service import DemoBalanceService
from app.services.trading.payout_service import PayoutService
from app.services.trading.trade_notification_service import TradeNotificationService
from app.services.trading.trade_state_service import TradeStateService
from app.services.wallet.wallet_notification_service import WalletNotificationService
from app.services.wallet.wallet_service import WalletService

logger = get_logger(__name__)

MAX_SETTLEMENT_ATTEMPTS = 3
BACKOFF_BASE_SECONDS = 1.0
MAX_BACKOFF_SECONDS = 8.0
TERMINAL_TRADE_STATUSES = {"WON", "LOST", "DRAW", "REJECTED", "CANCELLED", "SETTLEMENT_REVIEW"}


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


class SettlementService:
    """Settles expired trades using validated same-market-type settlement quotes."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.market_data = MarketDataService(db)
        self.balance_service = DemoBalanceService(db)
        self.state_service = TradeStateService(db)
        self.wallet_service = WalletService(db)

    async def settle_trade(
        self,
        trade_id: int,
        *,
        prefetched_quote: QuoteOut | None = None,
    ) -> Trade | None:
        """Idempotently settle a single trade; never settles twice or fabricates prices."""
        trade = self.db.scalar(
            select(Trade).where(Trade.id == trade_id).with_for_update()
        )
        if trade is None:
            return None

        if trade.status in TERMINAL_TRADE_STATUSES:
            return trade

        job = self.db.scalar(
            select(SettlementJob).where(SettlementJob.trade_id == trade.id).with_for_update()
        )
        asset = self.db.get(Asset, trade.asset_id)
        symbol = asset.symbol if asset else str(trade.asset_id)

        if trade.status == "OPEN":
            self.state_service.transition(
                trade,
                "EXPIRING",
                event_type="TRADE_EXPIRING",
                payload={"expiry_timestamp": trade.expiry_timestamp.isoformat()},
            )
        if trade.status in {"EXPIRING", "RESULT_PENDING"}:
            self.state_service.transition(
                trade,
                "SETTLING",
                event_type="TRADE_SETTLING",
            )

        quote = prefetched_quote or await self.market_data.get_latest_quote(
            trade.asset_id, market_type=trade.market_type
        )
        if (
            quote.price is None
            or quote.timestamp is None
            or quote.is_stale
            or quote.status in {"UNAVAILABLE", "DISCONNECTED", "STALE"}
        ):
            # Never fabricate a settlement price. Record retry or move to SETTLEMENT_REVIEW.
            if job is not None:
                job.attempts += 1
                job.last_error = quote.message or f"Settlement quote {quote.status}"
                if job.attempts >= MAX_SETTLEMENT_ATTEMPTS:
                    job.status = "SETTLEMENT_REVIEW"
                    self.state_service.transition(
                        trade,
                        "SETTLEMENT_REVIEW",
                        event_type="SETTLEMENT_QUOTE_UNAVAILABLE",
                        payload={"error": job.last_error, "attempts": job.attempts},
                    )
                else:
                    job.status = "PENDING"
                    self.state_service.transition(
                        trade,
                        "RESULT_PENDING",
                        event_type="TRADE_RESULT_PENDING",
                        payload={"error": job.last_error, "attempts": job.attempts},
                    )
            self.db.commit()
            return trade

        now = datetime.now(timezone.utc)
        expiry_utc = _as_utc(trade.expiry_timestamp)
        settlement_delay_ms = max(0.0, (now - expiry_utc).total_seconds() * 1000.0)
        self.db.add(
            TradePriceSnapshot(
                trade_id=trade.id,
                snapshot_type="SETTLEMENT",
                provider_id=trade.provider_id,
                market_type=trade.market_type,
                price=quote.price,
                provider_timestamp=quote.timestamp,
                received_at=now,
            )
        )

        result, terminal_status, profit_loss, total_return = PayoutService.calculate_outcome(
            direction=trade.direction,
            amount=trade.amount,
            payout_percentage=trade.payout_percentage,
            entry_price=trade.entry_price,
            settlement_price=quote.price,
            draw_policy="REFUND_STAKE",
        )
        logger.info(
            "Settled trade %s (%s) in %.1f ms after expiry",
            trade.public_trade_id,
            result,
            settlement_delay_ms,
        )

        trade.settlement_price = quote.price
        trade.settlement_timestamp = quote.timestamp
        trade.result = result
        trade.profit_loss = profit_loss
        trade.total_return = total_return

        if total_return > 0:
            tx_type = "TRADE_WIN_CREDIT" if result == "WIN" else "TRADE_DRAW_REFUND"
            self.balance_service.credit_settlement(
                account_id=trade.account_id,
                trade_id=trade.id,
                amount=total_return,
                transaction_type=tx_type,
                idempotency_key=f"settle:{trade.id}",
            )

        wallet, settled_txs = self.wallet_service.settle_trade_result(
            account_id=trade.account_id,
            trade_id=trade.id,
            stake_amount=trade.amount,
            profit_loss=profit_loss,
            result=terminal_status,
            symbol=symbol,
            idempotency_key=f"wallet_settle:{trade.id}",
        )

        self.state_service.transition(
            trade,
            terminal_status,
            event_type=f"TRADE_{terminal_status}",
            payload={
                "result": result,
                "settlement_price": str(quote.price),
                "profit_loss": str(profit_loss),
                "total_return": str(total_return),
            },
        )

        if job is not None:
            job.status = "COMPLETED"
            job.completed_at = now
            job.last_error = None

        self.db.commit()

        event_map = {
            "WON": "trade_won",
            "LOST": "trade_lost",
            "DRAW": "trade_draw",
        }
        await TradeNotificationService.publish_trade_event(
            trade,
            event_type=event_map.get(terminal_status, "trade_settled"),
            symbol=symbol,
        )
        await WalletNotificationService.publish_wallet_event(
            user_id=trade.user_id,
            account_id=trade.account_id,
            wallet_id=wallet.id,
            event_type="wallet.trade.settled",
            total_balance=wallet.current_balance,
            available_balance=wallet.available_balance,
            reserved_balance=wallet.reserved_balance,
            transaction_reference=settled_txs[-1].transaction_reference
            if settled_txs
            else None,
            amount=settled_txs[-1].amount if settled_txs else None,
        )
        return trade

    async def process_due_jobs(self) -> int:
        """Recover and process all due PENDING/PROCESSING settlement jobs."""
        now = datetime.now(timezone.utc)
        jobs = list(
            self.db.scalars(
                select(SettlementJob)
                .where(
                    SettlementJob.status.in_(["PENDING", "PROCESSING"]),
                )
                .order_by(SettlementJob.scheduled_at.asc())
            ).all()
        )
        due_jobs = [job for job in jobs if _as_utc(job.scheduled_at) <= now]
        if not due_jobs:
            return 0

        # Pre-fetch quotes concurrently once per unique (asset_id, market_type)
        trades_by_id = {
            t.id: t
            for t in self.db.scalars(
                select(Trade).where(Trade.id.in_([j.trade_id for j in due_jobs]))
            ).all()
        }
        unique_keys = {
            (t.asset_id, t.market_type)
            for t in trades_by_id.values()
            if t.status not in TERMINAL_TRADE_STATUSES
        }
        prefetched_quotes: dict[tuple[int, str], QuoteOut] = {}
        if unique_keys:
            keys_list = list(unique_keys)
            results = await asyncio.gather(
                *(
                    self.market_data.get_latest_quote(aid, market_type=mtype)
                    for aid, mtype in keys_list
                ),
                return_exceptions=True,
            )
            for key, res in zip(keys_list, results):
                if isinstance(res, QuoteOut):
                    prefetched_quotes[key] = res

        processed = 0
        for job in due_jobs:
            job.status = "PROCESSING"
            self.db.flush()
            trade = trades_by_id.get(job.trade_id)
            quote = (
                prefetched_quotes.get((trade.asset_id, trade.market_type))
                if trade is not None
                else None
            )
            await self.settle_trade(job.trade_id, prefetched_quote=quote)
            processed += 1
        return processed
