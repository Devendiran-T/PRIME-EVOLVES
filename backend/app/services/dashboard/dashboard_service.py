"""Consolidated dashboard aggregation service reusing existing domain repositories."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.account import Account
from app.models.market import Asset, MarketCandle, MarketQuote
from app.models.trading import Trade
from app.models.user import User
from app.models.wallet import DemoWallet, DemoWalletTransaction
from app.repositories.kyc_repository import KycRepository
from app.repositories.market_repository import MarketRepository
from app.schemas.dashboard import (
    AnalyticsPeriod,
    DashboardAlertOut,
    DashboardAnalyticsOut,
    DashboardBalanceOut,
    DashboardMarketItemOut,
    DashboardMarketOverviewOut,
    DashboardNotificationsSummaryOut,
    DashboardOverviewOut,
    DashboardTradeItemOut,
    DashboardTransactionItemOut,
    DashboardTrendPointOut,
)
from app.schemas.kyc import UserNotificationOut
from app.schemas.market import AssetCategoryOut
from app.services.users.user_service import to_user_out


def _as_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt


class DashboardService:
    """Builds user-isolated dashboard metrics and previews from authoritative records."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.market_repo = MarketRepository(db)
        self.kyc_repo = KycRepository(db)

    def _get_active_demo_account(self, user: User) -> Account | None:
        return self.db.scalar(
            select(Account)
            .where(Account.user_id == user.id, Account.account_type == "DEMO")
            .order_by(Account.is_active.desc(), Account.id.asc())
        )

    def get_balance(self, user: User) -> DashboardBalanceOut:
        settings = get_settings()
        acc = self._get_active_demo_account(user)
        if acc is None:
            return DashboardBalanceOut(
                real_trading_enabled=settings.real_trading_enabled
            )

        wallet = self.db.scalar(
            select(DemoWallet).where(
                DemoWallet.user_id == user.id,
                DemoWallet.account_id == acc.id,
            )
        )
        if wallet is not None:
            return DashboardBalanceOut(
                account_id=acc.id,
                account_number=acc.account_number,
                account_type="DEMO",
                currency=wallet.currency,
                total_balance=wallet.current_balance,
                available_balance=wallet.available_balance,
                reserved_balance=wallet.reserved_balance,
                is_virtual_funds=True,
                real_trading_enabled=settings.real_trading_enabled,
            )

        return DashboardBalanceOut(
            account_id=acc.id,
            account_number=acc.account_number,
            account_type="DEMO",
            currency=acc.currency,
            total_balance=acc.balance,
            available_balance=acc.balance,
            reserved_balance=Decimal("0.00000000"),
            is_virtual_funds=True,
            real_trading_enabled=settings.real_trading_enabled,
        )

    def get_verification_alerts(self, user: User) -> list[DashboardAlertOut]:
        alerts: list[DashboardAlertOut] = []
        if not user.email_verified:
            alerts.append(
                DashboardAlertOut(
                    code="VERIFY_EMAIL",
                    title="Verify your email",
                    message="Confirm your email address with a 6-digit OTP to secure account access.",
                    severity="warning",
                    action_label="Verify Email",
                    action_route="/verify-email",
                )
            )
        if not getattr(user, "phone_verified", False):
            alerts.append(
                DashboardAlertOut(
                    code="VERIFY_PHONE",
                    title="Complete phone verification",
                    message="Review and confirm your contact phone number in Profile settings.",
                    severity="info",
                    action_label="Update Phone",
                    action_route="/profile",
                )
            )

        kyc_status = getattr(user, "kyc_status", "NOT_STARTED")
        if kyc_status in {"NOT_STARTED", "INCOMPLETE", "EXPIRED"}:
            alerts.append(
                DashboardAlertOut(
                    code="COMPLETE_KYC",
                    title="Complete identity verification",
                    message="Submit your personal details, identity document, and proof of address.",
                    severity="warning",
                    action_label="Start Verification",
                    action_route="/verification",
                )
            )
        elif kyc_status in {"PENDING_REVIEW", "UNDER_REVIEW"}:
            alerts.append(
                DashboardAlertOut(
                    code="KYC_UNDER_REVIEW",
                    title="Verification under review",
                    message="Your KYC documents are queued for compliance review.",
                    severity="info",
                    action_label="View Status",
                    action_route="/verification",
                )
            )
        elif kyc_status in {"REJECTED", "RESUBMISSION_REQUIRED"}:
            alerts.append(
                DashboardAlertOut(
                    code="KYC_ACTION_REQUIRED",
                    title="Additional documents required",
                    message="Review compliance feedback and upload updated verification documents.",
                    severity="danger",
                    action_label="Resubmit KYC",
                    action_route="/verification",
                )
            )
        elif kyc_status == "APPROVED":
            alerts.append(
                DashboardAlertOut(
                    code="KYC_APPROVED",
                    title="Verification approved",
                    message="Your identity and address verification are approved.",
                    severity="success",
                    action_label="View Certificate",
                    action_route="/verification",
                )
            )

        return alerts

    def _build_market_item(self, asset: Asset) -> DashboardMarketItemOut:
        primary_mapping = next(
            (m for m in asset.provider_mappings if m.is_primary), None
        )
        provider_code = (
            primary_mapping.provider.code
            if primary_mapping and primary_mapping.provider
            else None
        )

        # Fetch latest validated quote strictly isolated by asset.id and asset.market_type
        latest_quote = self.db.scalar(
            select(MarketQuote)
            .where(
                MarketQuote.asset_id == asset.id,
                MarketQuote.market_type == asset.market_type,
            )
            .order_by(MarketQuote.provider_timestamp.desc(), MarketQuote.id.desc())
        )

        latest_price: Decimal | None = latest_quote.price if latest_quote else None
        quote_ts: datetime | None = (
            latest_quote.provider_timestamp if latest_quote else asset.last_data_update_at
        )
        movement_pct: Decimal | None = None

        if latest_quote is not None:
            ref_candle = self.db.scalar(
                select(MarketCandle)
                .where(
                    MarketCandle.asset_id == asset.id,
                    MarketCandle.market_type == asset.market_type,
                )
                .order_by(MarketCandle.candle_timestamp.asc())
            )
            if ref_candle is not None and ref_candle.open > Decimal("0"):
                movement_pct = (
                    (latest_quote.price - ref_candle.open) / ref_candle.open * Decimal("100")
                ).quantize(Decimal("0.01"))

        return DashboardMarketItemOut(
            id=asset.id,
            symbol=asset.symbol,
            display_name=asset.display_name,
            category_code=asset.category.code if asset.category else "",
            category_name=asset.category.name if asset.category else "",
            market_type=asset.market_type,
            status=asset.status,
            is_tradable=asset.is_tradable,
            payout_percentage=asset.payout_percentage,
            latest_price=latest_price,
            movement_pct=movement_pct,
            provider_code=provider_code,
            quote_timestamp=quote_ts,
        )

    def get_market_overview(self, limit: int = 12) -> DashboardMarketOverviewOut:
        categories = [
            AssetCategoryOut.model_validate(c)
            for c in self.market_repo.list_categories(active_only=True)
        ]
        assets = self.market_repo.list_assets()[:limit]
        items = [self._build_market_item(a) for a in assets]
        return DashboardMarketOverviewOut(categories=categories, items=items)

    def get_watchlist(self, user: User) -> list[DashboardMarketItemOut]:
        fav_ids = self.market_repo.list_favorite_asset_ids(user.id)
        if not fav_ids:
            return []
        assets = self.market_repo.list_assets()
        by_id = {a.id: a for a in assets}
        return [self._build_market_item(by_id[aid]) for aid in fav_ids if aid in by_id]

    def reorder_watchlist(
        self, user: User, asset_ids: list[int]
    ) -> list[DashboardMarketItemOut]:
        self.market_repo.reorder_favorites(user.id, asset_ids)
        return self.get_watchlist(user)

    def get_recent_trades(
        self, user: User, limit: int = 8
    ) -> list[DashboardTradeItemOut]:
        rows = list(
            self.db.scalars(
                select(Trade)
                .where(Trade.user_id == user.id)
                .order_by(Trade.created_at.desc(), Trade.id.desc())
                .limit(limit)
            ).all()
        )
        if not rows:
            return []
        asset_ids = {t.asset_id for t in rows}
        assets = list(
            self.db.scalars(select(Asset).where(Asset.id.in_(asset_ids))).all()
        )
        symbol_by_id = {a.id: a.symbol for a in assets}
        return [
            DashboardTradeItemOut(
                id=t.id,
                public_trade_id=t.public_trade_id,
                asset_symbol=symbol_by_id.get(t.asset_id, f"#{t.asset_id}"),
                market_type=t.market_type,
                direction=t.direction,
                amount=t.amount,
                currency=t.currency,
                entry_price=t.entry_price,
                settlement_price=t.settlement_price,
                expiry_timestamp=t.expiry_timestamp,
                status=t.status,
                result=t.result,
                profit_loss=t.profit_loss,
                created_at=t.created_at,
            )
            for t in rows
        ]

    def get_recent_transactions(
        self, user: User, limit: int = 8
    ) -> list[DashboardTransactionItemOut]:
        wallet = self.db.scalar(
            select(DemoWallet)
            .where(DemoWallet.user_id == user.id)
            .order_by(DemoWallet.id.asc())
        )
        if wallet is None:
            return []
        rows = list(
            self.db.scalars(
                select(DemoWalletTransaction)
                .where(DemoWalletTransaction.wallet_id == wallet.id)
                .order_by(
                    DemoWalletTransaction.created_at.desc(),
                    DemoWalletTransaction.id.desc(),
                )
                .limit(limit)
            ).all()
        )
        return [
            DashboardTransactionItemOut(
                id=tx.id,
                transaction_reference=tx.transaction_reference,
                transaction_type=tx.transaction_type,
                amount=tx.amount,
                currency=wallet.currency,
                status=tx.status,
                description=tx.description,
                created_at=tx.created_at,
            )
            for tx in rows
        ]

    def get_notifications(
        self, user: User, limit: int = 6
    ) -> DashboardNotificationsSummaryOut:
        rows = self.kyc_repo.list_notifications(user.id, limit=limit)
        unread = sum(1 for r in rows if not r.is_read)
        return DashboardNotificationsSummaryOut(
            unread_count=unread,
            items=[UserNotificationOut.model_validate(r) for r in rows],
        )

    def get_analytics(
        self, user: User, period: AnalyticsPeriod = "30d"
    ) -> DashboardAnalyticsOut:
        now = datetime.now(timezone.utc)
        cutoff: datetime | None = None
        if period == "today":
            cutoff = now.replace(hour=0, minute=0, second=0, microsecond=0)
        elif period == "7d":
            cutoff = now - timedelta(days=7)
        elif period == "30d":
            cutoff = now - timedelta(days=30)

        stmt = (
            select(Trade)
            .where(Trade.user_id == user.id, Trade.status == "SETTLED")
            .order_by(Trade.settlement_timestamp.asc(), Trade.id.asc())
        )
        settled = list(self.db.scalars(stmt).all())
        if cutoff is not None:
            settled = [
                t
                for t in settled
                if _as_utc(t.settlement_timestamp or t.created_at) >= cutoff
            ]

        total = len(settled)
        wins = sum(1 for t in settled if t.result == "WIN")
        losses = sum(1 for t in settled if t.result == "LOSS")
        draws = sum(1 for t in settled if t.result == "DRAW")

        win_rate = (
            (Decimal(wins) / Decimal(total) * Decimal("100")).quantize(Decimal("0.01"))
            if total > 0
            else Decimal("0.00")
        )
        net_pnl = Decimal("0.00000000")
        trend: list[DashboardTrendPointOut] = []
        for idx, t in enumerate(settled):
            pnl = t.profit_loss or Decimal("0.00000000")
            net_pnl += pnl
            ts = t.settlement_timestamp or t.created_at
            trend.append(
                DashboardTrendPointOut(
                    label=f"#{idx + 1}",
                    cumulative_pnl=net_pnl.quantize(Decimal("0.01")),
                    trade_pnl=pnl.quantize(Decimal("0.01")),
                    timestamp=ts,
                )
            )

        acc = self._get_active_demo_account(user)
        return DashboardAnalyticsOut(
            period=period,
            total_trades=total,
            winning_trades=wins,
            losing_trades=losses,
            draw_trades=draws,
            win_rate=win_rate,
            net_pnl=net_pnl.quantize(Decimal("0.01")),
            currency=acc.currency if acc else "USD",
            trend_points=trend[-20:],
        )

    def get_overview(
        self, user: User, period: AnalyticsPeriod = "30d"
    ) -> DashboardOverviewOut:
        first_name = (
            user.profile.first_name
            if user.profile and user.profile.first_name
            else (user.full_name.strip().split(" ")[0] if user.full_name else "Trader")
        )
        return DashboardOverviewOut(
            user=to_user_out(user),
            first_name=first_name,
            balance=self.get_balance(user),
            verification_alerts=self.get_verification_alerts(user),
            market_overview=self.get_market_overview(),
            watchlist=self.get_watchlist(user),
            recent_trades=self.get_recent_trades(user),
            recent_transactions=self.get_recent_transactions(user),
            notifications=self.get_notifications(user),
            analytics=self.get_analytics(user, period=period),
        )
