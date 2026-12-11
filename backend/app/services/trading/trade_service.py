"""Primary trade creation and query orchestration service."""

import asyncio
import time
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenException, NotFoundException, ValidationException
from app.models.market import Asset
from app.models.trading import Trade, TradePriceSnapshot
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.schemas.trading import CreateTradeRequest, TradeListResponse, TradeOut
from app.services.trading.demo_balance_service import DemoBalanceService
from app.services.trading.entry_price_service import EntryPriceService
from app.services.trading.expiry_service import ExpiryService
from app.services.trading.latency_tracker import execution_latency_tracker
from app.services.trading.trade_notification_service import TradeNotificationService
from app.services.trading.trade_state_service import TradeStateService
from app.services.trading.trade_validation_service import TradeValidationService
from app.services.wallet.wallet_notification_service import WalletNotificationService
from app.services.wallet.wallet_service import WalletService


def _ensure_utc(dt: datetime | None) -> datetime | None:
    if dt is None:
        return None
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _to_trade_out(trade: Trade, asset: Asset | None = None) -> TradeOut:
    return TradeOut(
        id=trade.id,
        public_trade_id=trade.public_trade_id,
        user_id=trade.user_id,
        account_id=trade.account_id,
        asset_id=trade.asset_id,
        asset_symbol=asset.symbol if asset else None,
        asset_name=asset.display_name if asset else None,
        asset_category=asset.category.code if asset and asset.category else None,
        provider_id=trade.provider_id,
        account_type=trade.account_type,
        market_type="OTC" if trade.market_type == "OTC" else "LIVE",
        direction="PUT" if trade.direction == "PUT" else "CALL",
        amount=trade.amount,
        currency=trade.currency,
        payout_percentage=trade.payout_percentage,
        capital_percentage=trade.capital_percentage,
        potential_profit=trade.potential_profit,
        expected_return=trade.expected_return,
        entry_price=trade.entry_price,
        entry_timestamp=_ensure_utc(trade.entry_timestamp),  # type: ignore[arg-type]
        expiry_duration=trade.expiry_duration,
        expiry_timestamp=_ensure_utc(trade.expiry_timestamp),  # type: ignore[arg-type]
        settlement_price=trade.settlement_price,
        settlement_timestamp=_ensure_utc(trade.settlement_timestamp),
        profit_loss=trade.profit_loss,
        total_return=trade.total_return,
        status=trade.status,
        result=trade.result,
        server_time=datetime.now(timezone.utc),
        created_at=_ensure_utc(trade.created_at),  # type: ignore[arg-type]
        updated_at=_ensure_utc(trade.updated_at),  # type: ignore[arg-type]
    )


class TradeService:
    """Coordinates validation, entry price capture, atomic stake debit, and expiry scheduling."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.validator = TradeValidationService(db)
        self.entry_service = EntryPriceService(db)
        self.balance_service = DemoBalanceService(db)
        self.expiry_service = ExpiryService(db)
        self.state_service = TradeStateService(db)
        self.audit_repo = AuditRepository(db)
        self.wallet_service = WalletService(db)

    async def place_trade(
        self,
        user: User,
        payload: CreateTradeRequest,
        *,
        ip_address: str | None = None,
    ) -> TradeOut:
        t_start = time.perf_counter()

        # Idempotent replay check
        existing = self.db.scalar(
            select(Trade).where(
                Trade.account_id == payload.account_id,
                Trade.idempotency_key == payload.idempotency_key,
            )
        )
        if existing is not None:
            if existing.user_id != user.id:
                raise ForbiddenException("Unauthorized account access.")
            if (
                existing.asset_id != payload.asset_id
                or existing.direction != payload.direction
                or existing.amount != payload.amount
            ):
                execution_latency_tracker.record_event("rejection")
                raise ValidationException(
                    "Idempotency key was already used for a different trade request."
                )
            execution_latency_tracker.record_event("duplicate")
            asset = self.db.get(Asset, existing.asset_id)
            return _to_trade_out(existing, asset)

        account, asset, mapping, payout_pct, _draw_policy = (
            self.validator.validate_trade_request(user, payload)
        )
        t_val_end = time.perf_counter()

        entry_price, provider_ts, received_at = await self.entry_service.capture_entry_price(
            asset, mapping=mapping
        )
        t_provider_end = time.perf_counter()
        now = datetime.now(timezone.utc)
        entry_window: str | None = None
        if payload.expiry_mode == "CLOCK":
            expiry_ts, entry_window, effective_duration = ExpiryService.compute_clock_expiry(
                now, duration_seconds=payload.expiry_seconds
            )
        else:
            expiry_ts = ExpiryService.compute_expiry_timestamp(now, payload.expiry_seconds)
            effective_duration = payload.expiry_seconds

        available_capital = account.balance
        capital_pct = (
            ((payload.amount / available_capital) * Decimal("100")).quantize(
                Decimal("0.0001"), rounding=ROUND_HALF_UP
            )
            if available_capital > Decimal("0")
            else Decimal("0.0000")
        )
        potential_profit = (
            (payload.amount * payout_pct) / Decimal("100")
        ).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        expected_return = (payload.amount + potential_profit).quantize(
            Decimal("0.01"), rounding=ROUND_HALF_UP
        )

        trade = Trade(
            public_trade_id=f"TRD-{uuid4().hex[:12].upper()}",
            user_id=user.id,
            account_id=account.id,
            asset_id=asset.id,
            provider_id=mapping.provider_id,
            account_type=account.account_type,
            market_type=asset.market_type,
            direction=payload.direction,
            amount=payload.amount,
            currency=account.currency,
            payout_percentage=payout_pct,
            capital_percentage=capital_pct,
            potential_profit=potential_profit,
            expected_return=expected_return,
            entry_price=entry_price,
            entry_timestamp=now,
            expiry_duration=effective_duration,
            expiry_timestamp=expiry_ts,
            status="PENDING",
            idempotency_key=payload.idempotency_key,
        )
        self.db.add(trade)
        self.db.flush()

        self.state_service.transition(
            trade,
            "VALIDATING",
            event_type="TRADE_VALIDATING",
            payload={
                "idempotency_key": payload.idempotency_key,
                "expiry_mode": payload.expiry_mode,
                "client_request_timestamp": (
                    payload.client_request_timestamp.isoformat()
                    if payload.client_request_timestamp
                    else None
                ),
            },
        )

        # Atomic stake debit via demo_ledger
        self.balance_service.debit_stake(
            account_id=account.id,
            trade_id=trade.id,
            amount=payload.amount,
            idempotency_key=f"debit:{account.id}:{payload.idempotency_key}",
        )
        wallet, rsv_tx = self.wallet_service.reserve_for_trade(
            account_id=account.id,
            trade_id=trade.id,
            amount=payload.amount,
            symbol=asset.symbol,
            idempotency_key=f"wallet_rsv:{account.id}:{payload.idempotency_key}",
        )

        # Immutable ENTRY snapshot
        self.db.add(
            TradePriceSnapshot(
                trade_id=trade.id,
                snapshot_type="ENTRY",
                provider_id=mapping.provider_id,
                market_type=asset.market_type,
                price=entry_price,
                provider_timestamp=provider_ts,
                received_at=received_at,
            )
        )

        self.state_service.transition(
            trade,
            "ACCEPTED",
            event_type="TRADE_ACCEPTED",
            payload={
                "entry_price": str(entry_price),
                "provider_id": mapping.provider_id,
                "accepted_at": now.isoformat(),
                "expiry_mode": payload.expiry_mode,
                "entry_window": entry_window,
            },
        )
        # Transition ACCEPTED -> OPEN and schedule persistent settlement job
        self.state_service.transition(
            trade,
            "OPEN",
            event_type="TRADE_OPENED",
            payload={
                "direction": trade.direction,
                "amount": str(trade.amount),
                "entry_price": str(entry_price),
                "execution_time": datetime.now(timezone.utc).isoformat(),
                "expiry_mode": payload.expiry_mode,
                "entry_window": entry_window,
                "expiry_timestamp": expiry_ts.isoformat(),
            },
        )
        self.expiry_service.schedule_settlement(trade)

        self.audit_repo.log(
            actor_user_id=user.id,
            action="TRADE_PLACED",
            resource_type="trade",
            resource_id=trade.public_trade_id,
            ip_address=ip_address,
            details={
                "symbol": asset.symbol,
                "market_type": trade.market_type,
                "direction": trade.direction,
                "amount": str(trade.amount),
            },
        )
        self.db.commit()
        self.db.refresh(trade)
        t_db_end = time.perf_counter()

        await asyncio.gather(
            TradeNotificationService.publish_trade_event(
                trade, event_type="trade_accepted", symbol=asset.symbol
            ),
            WalletNotificationService.publish_wallet_event(
                user_id=user.id,
                account_id=account.id,
                wallet_id=wallet.id,
                event_type="wallet.trade.reserved",
                total_balance=wallet.current_balance,
                available_balance=wallet.available_balance,
                reserved_balance=wallet.reserved_balance,
                transaction_reference=rsv_tx.transaction_reference,
                amount=rsv_tx.amount,
            ),
            return_exceptions=True,
        )
        t_ack_end = time.perf_counter()

        execution_latency_tracker.record(
            public_trade_id=trade.public_trade_id,
            symbol=asset.symbol,
            market_type=trade.market_type,
            direction=trade.direction,
            expiry_mode=payload.expiry_mode,
            validation_ms=(t_val_end - t_start) * 1000.0,
            provider_ms=(t_provider_end - t_val_end) * 1000.0,
            db_ms=(t_db_end - t_provider_end) * 1000.0,
            ack_ms=(t_ack_end - t_db_end) * 1000.0,
            total_ms=(t_ack_end - t_start) * 1000.0,
        )
        return _to_trade_out(trade, asset)

    def list_trades(
        self,
        user: User,
        *,
        statuses: list[str] | None = None,
        limit: int = 50,
    ) -> TradeListResponse:
        stmt = (
            select(Trade)
            .where(Trade.user_id == user.id)
            .order_by(desc(Trade.created_at), desc(Trade.id))
            .limit(limit)
        )
        if statuses:
            stmt = stmt.where(Trade.status.in_(statuses))
        trades = list(self.db.scalars(stmt).all())
        assets_map = {
            a.id: a
            for a in self.db.scalars(
                select(Asset).where(Asset.id.in_({t.asset_id for t in trades}))
            ).all()
        } if trades else {}
        items = [_to_trade_out(t, assets_map.get(t.asset_id)) for t in trades]
        return TradeListResponse(items=items, total=len(items))

    def get_trade_detail(self, user: User, trade_id: int) -> TradeOut:
        trade = self.db.get(Trade, trade_id)
        if trade is None:
            raise NotFoundException("Trade not found.")
        if trade.user_id != user.id:
            raise ForbiddenException("You are not authorized to view this trade.")
        asset = self.db.get(Asset, trade.asset_id)
        return _to_trade_out(trade, asset)
