"""PRD 09 Demo Execution, Demo Account Overview, Ledger, and Trade History service."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import asc, desc, func, select
from sqlalchemy.orm import Session

from app.core.exceptions import ForbiddenException, NotFoundException
from app.models.account import Account
from app.models.market import Asset, AssetCategory, MarketProvider
from app.models.trading import (
    DemoLedger,
    Trade,
    TradeEvent,
    TradePriceSnapshot,
)
from app.models.user import User
from app.repositories.account_repository import AccountRepository
from app.repositories.audit_repository import AuditRepository
from app.schemas.account import CreateDemoAccountRequest
from app.schemas.trading import (
    DemoAccountDetailOut,
    DemoLedgerEntryOut,
    DemoLedgerListOut,
    TradeDetailOut,
    TradeEventOut,
    TradeListResponse,
    TradeSnapshotOut,
    TradeStatusOut,
    TradeTimelineOut,
)
from app.services.accounts.account_service import AccountService
from app.services.trading.trade_service import _to_trade_out

OPEN_STATUSES = ("PENDING", "VALIDATING", "ACCEPTED", "OPEN", "EXPIRING", "SETTLING")
COMPLETED_STATUSES = ("WON", "LOST", "DRAW", "SETTLEMENT_REVIEW", "REJECTED", "CANCELLED")

LEDGER_LABELS: dict[str, str] = {
    "TRADE_STAKE_DEBIT": "DEMO_TRADE_STAKE",
    "TRADE_WIN_CREDIT": "DEMO_TRADE_WIN",
    "TRADE_DRAW_REFUND": "DEMO_TRADE_REFUND",
    "DEMO_INITIAL_CREDIT": "DEMO_INITIAL_CREDIT",
    "DEMO_ADMIN_ADJUSTMENT": "DEMO_ADMIN_ADJUSTMENT",
}


def _to_ledger_out(entry: DemoLedger, user_id: int) -> DemoLedgerEntryOut:
    mapped = LEDGER_LABELS.get(entry.transaction_type, entry.transaction_type)
    if entry.transaction_type == "TRADE_STAKE_DEBIT":
        desc_text = f"Demo trade stake deducted ({abs(entry.amount):.2f})"
    elif entry.transaction_type == "TRADE_WIN_CREDIT":
        desc_text = f"Winning demo trade return credited (+{entry.amount:.2f})"
    elif entry.transaction_type == "TRADE_DRAW_REFUND":
        desc_text = f"Tie / draw demo trade stake refunded (+{entry.amount:.2f})"
    else:
        desc_text = f"Demo ledger movement ({mapped})"

    return DemoLedgerEntryOut(
        id=entry.id,
        user_id=user_id,
        account_id=entry.account_id,
        trade_id=entry.trade_id,
        transaction_type=entry.transaction_type,
        display_type=mapped,
        amount=entry.amount,
        balance_before=entry.balance_before,
        balance_after=entry.balance_after,
        reference_id=entry.idempotency_key,
        description=desc_text,
        created_at=entry.created_at,
    )


class DemoExecutionService:
    """Provides demo account overview, ledger queries, filtered trade history, and trade timelines."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.account_repo = AccountRepository(db)
        self.audit_repo = AuditRepository(db)

    def _get_owned_demo_account(self, user: User) -> Account:
        demo = self.account_repo.get_user_account_by_type(user.id, "DEMO")
        if demo is None:
            raise NotFoundException(
                "No demo account found. Initialize a demo account first."
            )
        return demo

    def initialize_demo_account(
        self,
        user: User,
        *,
        currency: str = "USD",
        ip_address: str | None = None,
    ) -> DemoAccountDetailOut:
        existing = self.account_repo.get_user_account_by_type(user.id, "DEMO")
        if existing is None:
            AccountService(self.account_repo, self.audit_repo).create_demo_account(
                user,
                CreateDemoAccountRequest(currency=currency),
                ip_address=ip_address,
            )
        return self.get_demo_account_detail(user)

    def get_demo_account_detail(self, user: User) -> DemoAccountDetailOut:
        demo = self._get_owned_demo_account(user)
        open_trades = list(
            self.db.scalars(
                select(Trade).where(
                    Trade.user_id == user.id,
                    Trade.account_id == demo.id,
                    Trade.status.in_(OPEN_STATUSES),
                )
            ).all()
        )
        reserved = sum((t.amount for t in open_trades), Decimal("0.00000000"))
        completed_count = (
            self.db.scalar(
                select(func.count(Trade.id)).where(
                    Trade.user_id == user.id,
                    Trade.account_id == demo.id,
                    Trade.status.in_(COMPLETED_STATUSES),
                )
            )
            or 0
        )
        return DemoAccountDetailOut(
            account_id=demo.id,
            account_number=demo.account_number,
            account_type="DEMO",
            currency=demo.currency,
            status=demo.status,
            available_balance=demo.balance,
            reserved_balance=reserved,
            total_balance=demo.balance + reserved,
            open_trade_count=len(open_trades),
            completed_trade_count=int(completed_count),
            real_trading_enabled=False,
            created_at=demo.created_at,
        )

    def list_demo_ledger(
        self,
        user: User,
        *,
        limit: int = 50,
        offset: int = 0,
    ) -> DemoLedgerListOut:
        demo = self._get_owned_demo_account(user)
        base_stmt = select(DemoLedger).where(DemoLedger.account_id == demo.id)
        total = (
            self.db.scalar(
                select(func.count(DemoLedger.id)).where(
                    DemoLedger.account_id == demo.id
                )
            )
            or 0
        )
        rows = list(
            self.db.scalars(
                base_stmt.order_by(desc(DemoLedger.created_at), desc(DemoLedger.id))
                .limit(limit)
                .offset(offset)
            ).all()
        )
        return DemoLedgerListOut(
            items=[_to_ledger_out(row, user.id) for row in rows],
            total=int(total),
            limit=limit,
            offset=offset,
        )

    def query_demo_history(
        self,
        user: User,
        *,
        status_filter: str | None = None,
        market_mode: str | None = None,
        category_code: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        search: str | None = None,
        sort_by: str = "created_at",
        sort_dir: str = "desc",
        limit: int = 50,
        offset: int = 0,
        open_only: bool = False,
    ) -> TradeListResponse:
        demo = self.account_repo.get_user_account_by_type(user.id, "DEMO")
        if demo is None:
            return TradeListResponse(items=[], total=0, limit=limit, offset=offset)

        stmt = select(Trade).where(
            Trade.user_id == user.id,
            Trade.account_id == demo.id,
        )

        if open_only:
            stmt = stmt.where(Trade.status.in_(OPEN_STATUSES))
        elif status_filter:
            norm = status_filter.upper()
            if norm == "OPEN":
                stmt = stmt.where(Trade.status.in_(OPEN_STATUSES))
            elif norm in {"WON", "WIN"}:
                stmt = stmt.where(Trade.status == "WON")
            elif norm in {"LOST", "LOSS"}:
                stmt = stmt.where(Trade.status == "LOST")
            elif norm in {"DRAW", "REFUNDED"}:
                stmt = stmt.where(Trade.status == "DRAW")
            elif norm != "ALL":
                stmt = stmt.where(Trade.status == norm)

        if market_mode and market_mode.upper() in {"LIVE", "OTC"}:
            stmt = stmt.where(Trade.market_type == market_mode.upper())

        if category_code and category_code.upper() != "ALL":
            cat_asset_ids = list(
                self.db.scalars(
                    select(Asset.id)
                    .join(AssetCategory, Asset.category_id == AssetCategory.id)
                    .where(AssetCategory.code == category_code.upper())
                ).all()
            )
            if not cat_asset_ids:
                return TradeListResponse(items=[], total=0, limit=limit, offset=offset)
            stmt = stmt.where(Trade.asset_id.in_(cat_asset_ids))

        if date_from is not None:
            stmt = stmt.where(Trade.created_at >= date_from)
        if date_to is not None:
            stmt = stmt.where(Trade.created_at <= date_to)

        if search and search.strip():
            q = f"%{search.strip()}%"
            matching_assets = list(
                self.db.scalars(
                    select(Asset.id).where(
                        Asset.symbol.ilike(q) | Asset.display_name.ilike(q)
                    )
                ).all()
            )
            if matching_assets:
                stmt = stmt.where(
                    Trade.public_trade_id.ilike(q) | Trade.asset_id.in_(matching_assets)
                )
            else:
                stmt = stmt.where(Trade.public_trade_id.ilike(q))

        total = int(
            self.db.scalar(select(func.count()).select_from(stmt.subquery())) or 0
        )

        order_col = {
            "amount": Trade.amount,
            "expiry_timestamp": Trade.expiry_timestamp,
            "profit_loss": Trade.profit_loss,
        }.get(sort_by, Trade.created_at)
        order_expr = asc(order_col) if sort_dir.lower() == "asc" else desc(order_col)

        trades = list(
            self.db.scalars(
                stmt.order_by(order_expr, desc(Trade.id)).limit(limit).offset(offset)
            ).all()
        )
        assets_map = (
            {
                a.id: a
                for a in self.db.scalars(
                    select(Asset).where(Asset.id.in_({t.asset_id for t in trades}))
                ).all()
            }
            if trades
            else {}
        )
        return TradeListResponse(
            items=[_to_trade_out(t, assets_map.get(t.asset_id)) for t in trades],
            total=total,
            limit=limit,
            offset=offset,
        )

    def _get_owned_trade(self, user: User, trade_id: int) -> Trade:
        trade = self.db.get(Trade, trade_id)
        if trade is None:
            raise NotFoundException("Trade not found.")
        if trade.user_id != user.id:
            raise ForbiddenException("You are not authorized to access this trade.")
        return trade

    def get_trade_detail_full(self, user: User, trade_id: int) -> TradeDetailOut:
        trade = self._get_owned_trade(user, trade_id)
        asset = self.db.get(Asset, trade.asset_id)
        provider = self.db.get(MarketProvider, trade.provider_id)
        base = _to_trade_out(trade, asset)

        snapshots = list(
            self.db.scalars(
                select(TradePriceSnapshot)
                .where(TradePriceSnapshot.trade_id == trade.id)
                .order_by(TradePriceSnapshot.id.asc())
            ).all()
        )
        events = list(
            self.db.scalars(
                select(TradeEvent)
                .where(TradeEvent.trade_id == trade.id)
                .order_by(TradeEvent.id.asc())
            ).all()
        )
        ledger = list(
            self.db.scalars(
                select(DemoLedger)
                .where(DemoLedger.trade_id == trade.id)
                .order_by(DemoLedger.id.asc())
            ).all()
        )

        return TradeDetailOut(
            **base.model_dump(),
            provider_name=provider.name if provider else None,
            snapshots=[
                TradeSnapshotOut(
                    id=s.id,
                    snapshot_type=s.snapshot_type,
                    market_type=s.market_type,
                    price=s.price,
                    provider_timestamp=s.provider_timestamp,
                    received_at=s.received_at,
                )
                for s in snapshots
            ],
            events=[
                TradeEventOut(
                    id=e.id,
                    event_type=e.event_type,
                    previous_status=e.previous_status,
                    new_status=e.new_status,
                    event_payload=e.event_payload,
                    created_at=e.created_at,
                )
                for e in events
            ],
            ledger_entries=[_to_ledger_out(l, user.id) for l in ledger],
        )

    def get_trade_status(self, user: User, trade_id: int) -> TradeStatusOut:
        trade = self._get_owned_trade(user, trade_id)
        now = datetime.now(timezone.utc)
        exp = (
            trade.expiry_timestamp
            if trade.expiry_timestamp.tzinfo
            else trade.expiry_timestamp.replace(tzinfo=timezone.utc)
        )
        remaining = max(0, int((exp - now).total_seconds()))
        return TradeStatusOut(
            trade_id=trade.id,
            public_trade_id=trade.public_trade_id,
            status=trade.status,
            result=trade.result,
            entry_price=trade.entry_price,
            settlement_price=trade.settlement_price,
            entry_timestamp=trade.entry_timestamp,
            expiry_timestamp=trade.expiry_timestamp,
            server_time=now,
            remaining_seconds=remaining,
            profit_loss=trade.profit_loss,
            total_return=trade.total_return,
        )

    def get_trade_timeline(self, user: User, trade_id: int) -> TradeTimelineOut:
        trade = self._get_owned_trade(user, trade_id)
        snapshots = list(
            self.db.scalars(
                select(TradePriceSnapshot)
                .where(TradePriceSnapshot.trade_id == trade.id)
                .order_by(TradePriceSnapshot.id.asc())
            ).all()
        )
        events = list(
            self.db.scalars(
                select(TradeEvent)
                .where(TradeEvent.trade_id == trade.id)
                .order_by(TradeEvent.id.asc())
            ).all()
        )
        return TradeTimelineOut(
            trade_id=trade.id,
            public_trade_id=trade.public_trade_id,
            status=trade.status,
            events=[
                TradeEventOut(
                    id=e.id,
                    event_type=e.event_type,
                    previous_status=e.previous_status,
                    new_status=e.new_status,
                    event_payload=e.event_payload,
                    created_at=e.created_at,
                )
                for e in events
            ],
            snapshots=[
                TradeSnapshotOut(
                    id=s.id,
                    snapshot_type=s.snapshot_type,
                    market_type=s.market_type,
                    price=s.price,
                    provider_timestamp=s.provider_timestamp,
                    received_at=s.received_at,
                )
                for s in snapshots
            ],
        )
