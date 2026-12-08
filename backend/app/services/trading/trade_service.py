"""Primary trade creation and query orchestration service."""

from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from uuid import uuid4

from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.market import Asset
from app.models.trading import Trade, TradePriceSnapshot
from app.models.user import User
from app.repositories.audit_repository import AuditRepository
from app.schemas.trading import CreateTradeRequest, TradeListResponse, TradeOut
from app.services.trading.demo_balance_service import DemoBalanceService
from app.services.trading.entry_price_service import EntryPriceService
from app.services.trading.expiry_service import ExpiryService
from app.services.trading.trade_notification_service import TradeNotificationService
from app.services.trading.trade_state_service import TradeStateService
from app.services.trading.trade_validation_service import TradeValidationService
from app.services.wallet.wallet_notification_service import WalletNotificationService
from app.services.wallet.wallet_service import WalletService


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
        entry_timestamp=trade.entry_timestamp,
        expiry_duration=trade.expiry_duration,
        expiry_timestamp=trade.expiry_timestamp,
        settlement_price=trade.settlement_price,
        settlement_timestamp=trade.settlement_timestamp,
        profit_loss=trade.profit_loss,
        total_return=trade.total_return,
        status=trade.status,
        result=trade.result,
        server_time=datetime.now(timezone.utc),
        created_at=trade.created_at,
        updated_at=trade.updated_at,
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
            asset = self.db.get(Asset, existing.asset_id)
            return _to_trade_out(existing, asset)

        account, asset, mapping, payout_pct, _draw_policy = (
            self.validator.validate_trade_request(user, payload)
        )

        entry_price, provider_ts, received_at = await self.entry_service.capture_entry_price(
            asset
        )
        now = datetime.now(timezone.utc)
        expiry_ts = ExpiryService.compute_expiry_timestamp(now, payload.expiry_seconds)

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
            expiry_duration=payload.expiry_seconds,
            expiry_timestamp=expiry_ts,
            status="ACCEPTED",
            idempotency_key=payload.idempotency_key,
        )
        self.db.add(trade)
        self.db.flush()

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

        # Transition ACCEPTED -> OPEN and schedule persistent settlement job
        self.state_service.transition(
            trade,
            "OPEN",
            event_type="TRADE_OPENED",
            payload={
                "direction": trade.direction,
                "amount": str(trade.amount),
                "entry_price": str(entry_price),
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

        await TradeNotificationService.publish_trade_event(
            trade, event_type="trade_accepted", symbol=asset.symbol
        )
        await WalletNotificationService.publish_wallet_event(
            user_id=user.id,
            account_id=account.id,
            wallet_id=wallet.id,
            event_type="wallet.trade.reserved",
            total_balance=wallet.current_balance,
            available_balance=wallet.available_balance,
            reserved_balance=wallet.reserved_balance,
            transaction_reference=rsv_tx.transaction_reference,
            amount=rsv_tx.amount,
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
