"""PRD 15 read-only history aggregation, analytics, and global search services."""

from collections import defaultdict
from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal

from fastapi import HTTPException, status
from sqlalchemy import desc, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models.market import Asset, AssetCategory, MarketProvider
from app.models.system import AuditLog
from app.models.trading import Trade, TradeEvent
from app.models.wallet import DemoWallet, DemoWalletTransaction
from app.modules.deposits.models import Deposit
from app.modules.promotions.models import PromotionalReward, ReferralReward
from app.modules.withdrawals.models import Withdrawal
from app.modules.history.schemas import (
    ActivityTimelineItem,
    DailyPerformancePoint,
    GlobalSearchHit,
    GroupPerformanceItem,
    HistoryOverviewResponse,
    TradeDetailResponse,
    TradeEventTimelineItem,
    TradeHistoryItem,
    TradingPerformanceResponse,
    WalletTxHistoryItem,
)

SETTLED_RESULTS = {"WIN", "LOSS", "DRAW"}


def _quant(val: Decimal | None) -> Decimal:
    return Decimal(val or 0).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def get_history_overview(db: Session, user_id: int) -> HistoryOverviewResponse:
    """Compute overview summary directly from authoritative module tables."""
    trades = db.scalars(select(Trade).where(Trade.user_id == user_id)).all()
    open_cnt = sum(1 for t in trades if t.status in {"OPEN", "PENDING"})
    settled = [t for t in trades if t.result in SETTLED_RESULTS]
    wins = sum(1 for t in settled if t.result == "WIN")
    losses = sum(1 for t in settled if t.result == "LOSS")
    net_pnl = sum((Decimal(t.profit_loss or 0) for t in settled), Decimal("0.00"))

    dep_total = Decimal(
        str(
            db.scalar(
                select(func.coalesce(func.sum(Deposit.credited_amount), 0)).where(
                    Deposit.user_id == user_id, Deposit.status == "CREDITED"
                )
            )
            or 0
        )
    )
    wdr_total = Decimal(
        str(
            db.scalar(
                select(func.coalesce(func.sum(Withdrawal.requested_amount), 0)).where(
                    Withdrawal.user_id == user_id, Withdrawal.status == "COMPLETED"
                )
            )
            or 0
        )
    )
    rwd_total = Decimal(
        str(
            db.scalar(
                select(func.coalesce(func.sum(PromotionalReward.reward_amount), 0)).where(
                    PromotionalReward.user_id == user_id
                )
            )
            or 0
        )
    ) + Decimal(
        str(
            db.scalar(
                select(func.coalesce(func.sum(ReferralReward.reward_amount), 0)).where(
                    ReferralReward.recipient_user_id == user_id
                )
            )
            or 0
        )
    )

    return HistoryOverviewResponse(
        total_trades=len(trades),
        open_trades=open_cnt,
        completed_trades=len(settled),
        winning_trades=wins,
        losing_trades=losses,
        net_trading_result=_quant(net_pnl),
        total_deposits=_quant(dep_total),
        total_withdrawals=_quant(wdr_total),
        total_rewards=_quant(rwd_total),
    )


def _to_trade_item(
    t: Trade, asset: Asset | None, category: AssetCategory | None, provider: MarketProvider | None
) -> TradeHistoryItem:
    now = datetime.now(timezone.utc)
    exp = t.expiry_timestamp
    if exp.tzinfo is None:
        exp = exp.replace(tzinfo=timezone.utc)
    rem = max(0, int((exp - now).total_seconds())) if t.status in {"OPEN", "PENDING"} else 0

    return TradeHistoryItem(
        id=t.id,
        public_trade_id=t.public_trade_id,
        account_type=t.account_type,
        asset_id=t.asset_id,
        asset_symbol=asset.symbol if asset else f"#{t.asset_id}",
        asset_name=asset.display_name if asset else f"Asset #{t.asset_id}",
        asset_class=category.name if category else "Unknown",
        market_type=t.market_type,
        provider_code=provider.code if provider else "SIMULATED",
        direction=t.direction,
        amount=Decimal(t.amount).quantize(Decimal("0.01")),
        currency=t.currency,
        payout_percentage=Decimal(t.payout_percentage).quantize(Decimal("0.01")),
        entry_price=Decimal(t.entry_price),
        exit_price=Decimal(t.settlement_price) if t.settlement_price is not None else None,
        expiry_duration=t.expiry_duration,
        entry_timestamp=t.entry_timestamp,
        expiry_timestamp=t.expiry_timestamp,
        settlement_timestamp=t.settlement_timestamp,
        remaining_seconds=rem,
        profit_loss=Decimal(t.profit_loss).quantize(Decimal("0.01"))
        if t.profit_loss is not None
        else None,
        total_return=Decimal(t.total_return).quantize(Decimal("0.01"))
        if t.total_return is not None
        else None,
        status=t.status,
        result=t.result,
        created_at=t.created_at,
    )


def list_trade_history(
    db: Session,
    *,
    user_id: int,
    account_type: str | None = None,
    market_type: str | None = None,
    direction: str | None = None,
    asset_class: str | None = None,
    status_filter: str | None = None,
    outcome: str | None = None,
    search: str | None = None,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
    open_only: bool = False,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[TradeHistoryItem], int]:
    """Query user trades with server-side filtering and pagination."""
    stmt = (
        select(Trade, Asset, AssetCategory, MarketProvider)
        .outerjoin(Asset, Trade.asset_id == Asset.id)
        .outerjoin(AssetCategory, Asset.category_id == AssetCategory.id)
        .outerjoin(MarketProvider, Trade.provider_id == MarketProvider.id)
        .where(Trade.user_id == user_id)
    )
    if open_only:
        stmt = stmt.where(Trade.status.in_(["OPEN", "PENDING"]))
    if account_type:
        stmt = stmt.where(Trade.account_type == account_type.strip().upper())
    if market_type:
        stmt = stmt.where(Trade.market_type == market_type.strip().upper())
    if direction:
        stmt = stmt.where(Trade.direction == direction.strip().upper())
    if asset_class:
        stmt = stmt.where(func.lower(AssetCategory.name) == asset_class.strip().lower())
    if status_filter:
        stmt = stmt.where(Trade.status == status_filter.strip().upper())
    if outcome:
        stmt = stmt.where(Trade.result == outcome.strip().upper())
    if date_from:
        stmt = stmt.where(Trade.created_at >= date_from)
    if date_to:
        stmt = stmt.where(Trade.created_at <= date_to)
    if search:
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Trade.public_trade_id.ilike(pattern),
                Asset.symbol.ilike(pattern),
                Asset.display_name.ilike(pattern),
            )
        )

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)
    rows = db.execute(
        stmt.order_by(desc(Trade.created_at), desc(Trade.id))
        .limit(limit)
        .offset(offset)
    ).all()
    return [_to_trade_item(t, a, c, p) for t, a, c, p in rows], total


def get_trade_detail(
    db: Session, *, user_id: int, trade_identifier: str
) -> TradeDetailResponse:
    """Fetch single owned trade by numeric ID or public_trade_id + event timeline."""
    cond = (
        Trade.id == int(trade_identifier)
        if trade_identifier.isdigit()
        else Trade.public_trade_id == trade_identifier
    )
    row = db.execute(
        select(Trade, Asset, AssetCategory, MarketProvider)
        .outerjoin(Asset, Trade.asset_id == Asset.id)
        .outerjoin(AssetCategory, Asset.category_id == AssetCategory.id)
        .outerjoin(MarketProvider, Trade.provider_id == MarketProvider.id)
        .where(Trade.user_id == user_id, cond)
    ).first()
    if not row:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Trade not found."
        )
    t, a, c, p = row
    events = db.scalars(
        select(TradeEvent)
        .where(TradeEvent.trade_id == t.id)
        .order_by(TradeEvent.id.asc())
    ).all()
    base = _to_trade_item(t, a, c, p)
    return TradeDetailResponse(
        **base.model_dump(),
        events=[
            TradeEventTimelineItem(
                event_type=ev.event_type,
                event_data=ev.event_data_json if hasattr(ev, "event_data_json") else None,
                created_at=ev.created_at,
            )
            for ev in events
        ],
    )


def get_trading_performance(
    db: Session,
    *,
    user_id: int,
    date_from: datetime | None = None,
    date_to: datetime | None = None,
) -> TradingPerformanceResponse:
    """Calculate trading analytics strictly from settled trade records."""
    stmt = (
        select(Trade, Asset, AssetCategory)
        .outerjoin(Asset, Trade.asset_id == Asset.id)
        .outerjoin(AssetCategory, Asset.category_id == AssetCategory.id)
        .where(Trade.user_id == user_id, Trade.result.in_(SETTLED_RESULTS))
    )
    if date_from:
        stmt = stmt.where(Trade.created_at >= date_from)
    if date_to:
        stmt = stmt.where(Trade.created_at <= date_to)

    rows = db.execute(stmt.order_by(Trade.created_at.asc())).all()
    total_trades = len(rows)
    wins = 0
    losses = 0
    invested = Decimal("0.00")
    gross_payout = Decimal("0.00")
    total_profit = Decimal("0.00")
    total_loss = Decimal("0.00")
    payout_sum = Decimal("0.00")

    daily_map: dict[str, dict] = defaultdict(
        lambda: {"count": 0, "wins": 0, "losses": 0, "pnl": Decimal("0.00")}
    )
    class_map: dict[str, dict] = defaultdict(
        lambda: {"count": 0, "wins": 0, "losses": 0, "pnl": Decimal("0.00")}
    )
    mode_map: dict[str, dict] = defaultdict(
        lambda: {"count": 0, "wins": 0, "losses": 0, "pnl": Decimal("0.00")}
    )

    for t, _a, cat in rows:
        amt = Decimal(t.amount)
        pnl = Decimal(t.profit_loss or 0)
        ret = Decimal(t.total_return or 0)
        invested += amt
        gross_payout += ret
        payout_sum += Decimal(t.payout_percentage)

        if t.result == "WIN":
            wins += 1
            total_profit += max(Decimal("0.00"), pnl)
        elif t.result == "LOSS":
            losses += 1
            total_loss += abs(min(Decimal("0.00"), pnl))

        day_key = t.created_at.strftime("%Y-%m-%d")
        daily_map[day_key]["count"] += 1
        daily_map[day_key]["pnl"] += pnl
        if t.result == "WIN":
            daily_map[day_key]["wins"] += 1
        elif t.result == "LOSS":
            daily_map[day_key]["losses"] += 1

        cls_name = cat.name if cat else "Other"
        class_map[cls_name]["count"] += 1
        class_map[cls_name]["pnl"] += pnl
        if t.result == "WIN":
            class_map[cls_name]["wins"] += 1
        elif t.result == "LOSS":
            class_map[cls_name]["losses"] += 1

        mode_map[t.market_type]["count"] += 1
        mode_map[t.market_type]["pnl"] += pnl
        if t.result == "WIN":
            mode_map[t.market_type]["wins"] += 1
        elif t.result == "LOSS":
            mode_map[t.market_type]["losses"] += 1

    decided = wins + losses
    win_rate = (
        (Decimal(wins) * Decimal("100") / Decimal(decided)).quantize(Decimal("0.01"))
        if decided > 0
        else Decimal("0.00")
    )
    avg_amt = (invested / Decimal(total_trades)).quantize(Decimal("0.01")) if total_trades > 0 else Decimal("0.00")
    avg_payout = (payout_sum / Decimal(total_trades)).quantize(Decimal("0.01")) if total_trades > 0 else Decimal("0.00")

    def _group_list(src: dict[str, dict]) -> list[GroupPerformanceItem]:
        out: list[GroupPerformanceItem] = []
        for grp, d in sorted(src.items()):
            dec = d["wins"] + d["losses"]
            wr = (
                (Decimal(d["wins"]) * Decimal("100") / Decimal(dec)).quantize(Decimal("0.01"))
                if dec > 0
                else Decimal("0.00")
            )
            out.append(
                GroupPerformanceItem(
                    group=grp,
                    total_trades=d["count"],
                    winning_trades=d["wins"],
                    losing_trades=d["losses"],
                    win_rate=wr,
                    net_pnl=_quant(d["pnl"]),
                )
            )
        return out

    return TradingPerformanceResponse(
        total_trades=total_trades,
        winning_trades=wins,
        losing_trades=losses,
        win_rate=win_rate,
        total_invested=_quant(invested),
        total_gross_payout=_quant(gross_payout),
        total_profit=_quant(total_profit),
        total_loss=_quant(total_loss),
        net_result=_quant(total_profit - total_loss),
        average_trade_amount=avg_amt,
        average_payout_rate=avg_payout,
        daily_activity=[
            DailyPerformancePoint(
                date=k,
                trade_count=v["count"],
                winning_trades=v["wins"],
                losing_trades=v["losses"],
                net_pnl=_quant(v["pnl"]),
            )
            for k, v in sorted(daily_map.items())
        ],
        by_asset_class=_group_list(class_map),
        live_vs_otc=_group_list(mode_map),
    )


def list_wallet_transactions(
    db: Session,
    *,
    user_id: int,
    tx_type: str | None = None,
    limit: int = 20,
    offset: int = 0,
) -> tuple[list[WalletTxHistoryItem], int]:
    """Read immutable DemoWalletTransaction records for user."""
    base = (
        select(DemoWalletTransaction)
        .join(DemoWallet, DemoWalletTransaction.wallet_id == DemoWallet.id)
        .where(DemoWallet.user_id == user_id)
    )
    if tx_type:
        base = base.where(DemoWalletTransaction.transaction_type == tx_type.strip().upper())

    total = int(db.scalar(select(func.count()).select_from(base.subquery())) or 0)
    rows = db.scalars(
        base.options(selectinload(DemoWalletTransaction.wallet))
        .order_by(desc(DemoWalletTransaction.created_at), desc(DemoWalletTransaction.id))
        .limit(limit)
        .offset(offset)
    ).all()
    items: list[WalletTxHistoryItem] = []
    for r in rows:
        amt = abs(_quant(r.amount))
        is_debit = Decimal(r.new_balance) < Decimal(r.previous_balance)
        direction = "DEBIT" if is_debit else "CREDIT"
        items.append(
            WalletTxHistoryItem(
                id=r.id,
                transaction_reference=r.transaction_reference,
                transaction_type=r.transaction_type,
                direction=direction,
                debit=amt if is_debit else Decimal("0.00"),
                credit=Decimal("0.00") if is_debit else amt,
                currency=r.wallet.currency if r.wallet else "USD",
                balance_after=_quant(r.new_balance),
                description=r.description,
                related_trade_id=r.related_trade_id,
                status=r.status,
                created_at=r.created_at,
            )
        )
    return items, total


def list_account_activity(
    db: Session,
    *,
    user_id: int,
    activity_type: str | None = None,
    limit: int = 30,
    offset: int = 0,
) -> tuple[list[ActivityTimelineItem], int]:
    """Build unified chronological activity feed across Trades, Deposits, Withdrawals, Rewards & Audits."""
    events: list[ActivityTimelineItem] = []

    for t in db.scalars(
        select(Trade).where(Trade.user_id == user_id).order_by(desc(Trade.created_at)).limit(50)
    ).all():
        events.append(
            ActivityTimelineItem(
                id=f"trade-{t.id}",
                module="TRADING",
                activity_type="TRADE",
                title=f"{t.direction} {t.market_type} Trade ({t.account_type})",
                description=f"Amount {Decimal(t.amount):.2f} {t.currency} • Outcome {t.result or t.status}",
                reference_id=t.public_trade_id,
                status=t.result or t.status,
                timestamp=t.created_at,
            )
        )

    for d in db.scalars(
        select(Deposit).where(Deposit.user_id == user_id).order_by(desc(Deposit.created_at)).limit(50)
    ).all():
        events.append(
            ActivityTimelineItem(
                id=f"deposit-{d.id}",
                module="DEPOSITS",
                activity_type="DEPOSIT",
                title="Sandbox Deposit Request",
                description=f"{Decimal(d.requested_amount):.2f} {d.requested_currency}",
                reference_id=d.deposit_reference,
                status=d.status,
                timestamp=d.created_at,
            )
        )

    for w in db.scalars(
        select(Withdrawal).where(Withdrawal.user_id == user_id).order_by(desc(Withdrawal.created_at)).limit(50)
    ).all():
        events.append(
            ActivityTimelineItem(
                id=f"withdrawal-{w.id}",
                module="WITHDRAWALS",
                activity_type="WITHDRAWAL",
                title="Sandbox Withdrawal Request",
                description=f"{Decimal(w.requested_amount):.2f} {w.currency} (payout {Decimal(w.final_payout_amount):.2f})",
                reference_id=w.withdrawal_reference,
                status=w.status,
                timestamp=w.created_at,
            )
        )

    for r in db.scalars(
        select(PromotionalReward)
        .options(selectinload(PromotionalReward.campaign))
        .where(PromotionalReward.user_id == user_id)
        .order_by(desc(PromotionalReward.issued_at))
        .limit(50)
    ).all():
        events.append(
            ActivityTimelineItem(
                id=f"reward-{r.id}",
                module="PROMOTIONS",
                activity_type="REWARD",
                title=f"Promotional Reward ({r.campaign.campaign_name})",
                description=f"+{Decimal(r.reward_amount):.2f} {r.currency} sandbox credit",
                reference_id=r.reward_reference,
                status=r.reward_status,
                timestamp=r.issued_at,
            )
        )

    for al in db.scalars(
        select(AuditLog).where(AuditLog.actor_user_id == user_id).order_by(desc(AuditLog.created_at)).limit(50)
    ).all():
        events.append(
            ActivityTimelineItem(
                id=f"audit-{al.id}",
                module="SECURITY",
                activity_type="AUDIT",
                title=al.action.replace("_", " ").title(),
                description=f"{al.resource_type} {al.resource_id or ''}".strip(),
                reference_id=al.resource_id,
                status="RECORDED",
                timestamp=al.created_at,
            )
        )

    if activity_type:
        target = activity_type.strip().upper()
        events = [e for e in events if e.activity_type == target]

    events.sort(
        key=lambda e: e.timestamp.replace(tzinfo=timezone.utc)
        if e.timestamp.tzinfo is None
        else e.timestamp,
        reverse=True,
    )
    total = len(events)
    return events[offset : offset + limit], total


def global_history_search(
    db: Session, *, user_id: int, query: str, limit: int = 25
) -> list[GlobalSearchHit]:
    """Search across user's trades, deposits, withdrawals, wallet tx, and rewards."""
    q = query.strip()
    if not q:
        return []
    pattern = f"%{q}%"
    hits: list[GlobalSearchHit] = []

    trades, _ = list_trade_history(db, user_id=user_id, search=q, limit=limit, offset=0)
    for t in trades:
        hits.append(
            GlobalSearchHit(
                module="TRADING",
                reference_id=t.public_trade_id,
                title=f"{t.asset_symbol} {t.direction} ({t.market_type})",
                subtitle=f"Entry {t.entry_price} • {t.account_type}",
                status=t.result or t.status,
                amount=t.amount,
                currency=t.currency,
                timestamp=t.created_at,
            )
        )

    for d in db.scalars(
        select(Deposit)
        .where(
            Deposit.user_id == user_id,
            or_(
                Deposit.deposit_reference.ilike(pattern),
                Deposit.provider_transaction_id.ilike(pattern),
            ),
        )
        .limit(limit)
    ).all():
        hits.append(
            GlobalSearchHit(
                module="DEPOSITS",
                reference_id=d.deposit_reference,
                title="Sandbox Deposit",
                subtitle=d.provider_transaction_id or d.provider_session_id or "Sandbox",
                status=d.status,
                amount=_quant(d.requested_amount),
                currency=d.requested_currency,
                timestamp=d.created_at,
            )
        )

    for w in db.scalars(
        select(Withdrawal)
        .where(
            Withdrawal.user_id == user_id,
            or_(
                Withdrawal.withdrawal_reference.ilike(pattern),
                Withdrawal.provider_payout_reference.ilike(pattern),
            ),
        )
        .limit(limit)
    ).all():
        hits.append(
            GlobalSearchHit(
                module="WITHDRAWALS",
                reference_id=w.withdrawal_reference,
                title="Sandbox Withdrawal",
                subtitle=w.provider_payout_reference or "Sandbox",
                status=w.status,
                amount=_quant(w.requested_amount),
                currency=w.currency,
                timestamp=w.created_at,
            )
        )

    for tx in db.scalars(
        select(DemoWalletTransaction)
        .join(DemoWallet, DemoWalletTransaction.wallet_id == DemoWallet.id)
        .options(selectinload(DemoWalletTransaction.wallet))
        .where(
            DemoWallet.user_id == user_id,
            DemoWalletTransaction.transaction_reference.ilike(pattern),
        )
        .limit(limit)
    ).all():
        hits.append(
            GlobalSearchHit(
                module="WALLET",
                reference_id=tx.transaction_reference,
                title=tx.transaction_type,
                subtitle=tx.description or tx.transaction_type,
                status=tx.status,
                amount=abs(_quant(tx.amount)),
                currency=tx.wallet.currency if tx.wallet else "USD",
                timestamp=tx.created_at,
            )
        )

    for r in db.scalars(
        select(PromotionalReward)
        .options(selectinload(PromotionalReward.campaign))
        .where(
            PromotionalReward.user_id == user_id,
            PromotionalReward.reward_reference.ilike(pattern),
        )
        .limit(limit)
    ).all():
        hits.append(
            GlobalSearchHit(
                module="PROMOTIONS",
                reference_id=r.reward_reference,
                title=r.campaign.campaign_name,
                subtitle="Sandbox Non-Withdrawable Reward",
                status=r.reward_status,
                amount=_quant(r.reward_amount),
                currency=r.currency,
                timestamp=r.issued_at,
            )
        )

    hits.sort(
        key=lambda h: h.timestamp.replace(tzinfo=timezone.utc)
        if h.timestamp.tzinfo is None
        else h.timestamp,
        reverse=True,
    )
    return hits[:limit]
