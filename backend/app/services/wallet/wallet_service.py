"""Core virtual DEMO wallet, ledger, reset, analytics, and statement orchestration."""

from datetime import datetime, timedelta, timezone
from decimal import Decimal
import math
from uuid import uuid4

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import (
    ConflictException,
    ForbiddenException,
    NotFoundException,
    ValidationException,
)
from app.models.account import Account
from app.models.system import SystemSetting
from app.models.trading import Trade
from app.models.user import User
from app.models.wallet import (
    DemoWallet,
    DemoWalletAdjustment,
    DemoWalletResetHistory,
    DemoWalletTransaction,
)
from app.repositories.audit_repository import AuditRepository
from app.schemas.wallet import (
    AnalyticsRange,
    BalanceHistoryPoint,
    DemoResetResponse,
    DemoWalletOut,
    StatementPreviewOut,
    WalletAnalyticsOut,
    WalletBalanceOut,
    WalletFilterScope,
    WalletSummaryOut,
    WalletTransactionListResponse,
    WalletTransactionOut,
)
from app.services.wallet.wallet_constants import (
    CREDIT_TX_TYPES,
    DEBIT_TX_TYPES,
    DEFAULT_DEMO_INITIAL_BALANCE,
    DEFAULT_DEMO_RESET_MAX_PER_DAY,
    TRADE_ACTIVITY_TX_TYPES,
    TX_ADMIN_DEMO_ADJUSTMENT,
    TX_DEMO_BALANCE_RESET,
    TX_DEMO_TRADE_LOSS,
    TX_DEMO_TRADE_PROFIT,
    TX_DEMO_TRADE_RELEASE,
    TX_DEMO_TRADE_RESERVATION,
    TX_INITIAL_DEMO_CREDIT,
    TX_STATUS_COMPLETED,
)
from app.services.wallet.ledger_service import LedgerService
from app.services.wallet.wallet_reconciliation_service import WalletReconciliationService


def _as_utc(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=timezone.utc)


def _new_tx_ref(prefix: str = "WLT") -> str:
    return f"{prefix}-{uuid4().hex[:12].upper()}"


class WalletService:
    """Manages virtual DEMO wallets, immutable ledger entries, resets, and analytics."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.audit_repo = AuditRepository(db)
        self.reconciler = WalletReconciliationService(db)
        self.ledger = LedgerService(db)

    def _get_configured_initial_balance(self) -> Decimal:
        row = self.db.scalar(
            select(SystemSetting).where(
                SystemSetting.setting_key == "demo_initial_balance"
            )
        )
        raw = row.setting_value if row and row.setting_value else DEFAULT_DEMO_INITIAL_BALANCE
        return Decimal(str(raw)).quantize(Decimal("0.00000001"))

    def _get_reset_config(self) -> tuple[bool, int]:
        enabled_row = self.db.scalar(
            select(SystemSetting).where(
                SystemSetting.setting_key == "demo_reset_enabled"
            )
        )
        max_row = self.db.scalar(
            select(SystemSetting).where(
                SystemSetting.setting_key == "demo_reset_max_daily"
            )
        )
        enabled = (
            True
            if enabled_row is None
            else enabled_row.setting_value.lower() == "true"
        )
        max_daily = (
            int(max_row.setting_value)
            if max_row and max_row.setting_value.isdigit()
            else DEFAULT_DEMO_RESET_MAX_PER_DAY
        )
        return enabled, max_daily

    def ensure_demo_wallet(
        self,
        *,
        user_id: int,
        account_id: int,
        initial_balance: Decimal | None = None,
    ) -> DemoWallet:
        """Create a DEMO wallet once for an eligible DEMO account and credit initial balance once."""
        existing = self.db.scalar(
            select(DemoWallet).where(DemoWallet.account_id == account_id)
        )
        if existing is not None:
            return existing

        account = self.db.get(Account, account_id)
        if account is None:
            raise NotFoundException("Account not found.")
        if account.user_id != user_id:
            raise ForbiddenException("Unauthorized account access.")
        if account.account_type != "DEMO":
            raise ForbiddenException(
                "Real-money wallets and funding are disabled until regulatory authorization."
            )

        configured_init = (
            initial_balance
            if initial_balance is not None
            else self._get_configured_initial_balance()
        )
        seed_balance = (
            account.balance if account.balance > Decimal("0") else configured_init
        ).quantize(Decimal("0.00000001"))

        if account.balance <= Decimal("0"):
            account.balance = seed_balance

        wallet = DemoWallet(
            user_id=user_id,
            account_id=account_id,
            currency=account.currency,
            initial_balance=seed_balance,
            current_balance=seed_balance,
            available_balance=seed_balance,
            reserved_balance=Decimal("0.00000000"),
            status="ACTIVE",
        )
        self.db.add(wallet)
        self.db.flush()

        init_key = f"init:{account_id}"
        existing_tx = self.db.scalar(
            select(DemoWalletTransaction).where(
                DemoWalletTransaction.idempotency_key == init_key
            )
        )
        if existing_tx is None and seed_balance > Decimal("0"):
            init_ref = _new_tx_ref("INIT")
            self.db.add(
                DemoWalletTransaction(
                    wallet_id=wallet.id,
                    transaction_reference=init_ref,
                    transaction_type=TX_INITIAL_DEMO_CREDIT,
                    amount=seed_balance,
                    previous_balance=Decimal("0.00000000"),
                    new_balance=seed_balance,
                    status=TX_STATUS_COMPLETED,
                    related_trade_id=None,
                    description=f"Initial virtual DEMO credit ({seed_balance:.2f} {account.currency})",
                    metadata_json={"account_id": account_id, "currency": account.currency},
                    idempotency_key=init_key,
                )
            )
            self.db.flush()
            self.ledger.post_balanced_journal(
                wallet=wallet,
                user_id=user_id,
                transaction_reference=init_ref,
                transaction_type=TX_INITIAL_DEMO_CREDIT,
                idempotency_key=f"jrn:{init_key}",
                description=f"Initial virtual DEMO credit ({seed_balance:.2f} {account.currency})",
                lines=[
                    ("SYSTEM_VIRTUAL_TREASURY", seed_balance, Decimal("0")),
                    ("AVAILABLE_DEMO", Decimal("0"), seed_balance),
                ],
            )
        return wallet

    def _resolve_user_demo_account(
        self, user: User, account_id: int | None = None
    ) -> Account:
        if account_id is not None:
            account = self.db.get(Account, account_id)
            if account is None:
                raise NotFoundException("Account not found.")
            if account.user_id != user.id:
                raise ForbiddenException("You are not authorized to access this wallet.")
            if account.account_type != "DEMO":
                raise ForbiddenException(
                    "Real-money wallet operations are disabled until regulatory authorization."
                )
            return account

        account = self.db.scalar(
            select(Account).where(
                Account.user_id == user.id,
                Account.account_type == "DEMO",
            )
        )
        if account is None:
            raise NotFoundException("No DEMO account found for this user.")
        return account

    def _compute_pnl_totals(self, wallet_id: int) -> tuple[Decimal, Decimal]:
        profit_sum = self.db.scalar(
            select(func.coalesce(func.sum(DemoWalletTransaction.amount), 0)).where(
                DemoWalletTransaction.wallet_id == wallet_id,
                DemoWalletTransaction.transaction_type == TX_DEMO_TRADE_PROFIT,
                DemoWalletTransaction.status == TX_STATUS_COMPLETED,
            )
        )
        loss_sum = self.db.scalar(
            select(func.coalesce(func.sum(DemoWalletTransaction.amount), 0)).where(
                DemoWalletTransaction.wallet_id == wallet_id,
                DemoWalletTransaction.transaction_type == TX_DEMO_TRADE_LOSS,
                DemoWalletTransaction.status == TX_STATUS_COMPLETED,
            )
        )
        total_profit = Decimal(str(profit_sum or 0)).quantize(Decimal("0.00000001"))
        total_loss = abs(Decimal(str(loss_sum or 0))).quantize(Decimal("0.00000001"))
        return total_profit, total_loss

    def _to_wallet_out(self, wallet: DemoWallet, account: Account) -> DemoWalletOut:
        total_profit, total_loss = self._compute_pnl_totals(wallet.id)
        return DemoWalletOut(
            id=wallet.id,
            user_id=wallet.user_id,
            account_id=wallet.account_id,
            account_number=account.account_number,
            account_type="DEMO",
            currency=wallet.currency,
            initial_balance=wallet.initial_balance,
            current_balance=wallet.current_balance,
            available_balance=wallet.available_balance,
            reserved_balance=wallet.reserved_balance,
            total_profit=total_profit,
            total_loss=total_loss,
            net_pnl=(total_profit - total_loss).quantize(Decimal("0.00000001")),
            status=wallet.status,
            real_funding_enabled=False,
            created_at=_as_utc(wallet.created_at),
            updated_at=_as_utc(wallet.updated_at),
        )

    @staticmethod
    def _to_tx_out(tx: DemoWalletTransaction) -> WalletTransactionOut:
        return WalletTransactionOut(
            id=tx.id,
            wallet_id=tx.wallet_id,
            transaction_reference=tx.transaction_reference,
            transaction_type=tx.transaction_type,
            amount=tx.amount,
            previous_balance=tx.previous_balance,
            new_balance=tx.new_balance,
            status=tx.status,
            related_trade_id=tx.related_trade_id,
            description=tx.description,
            metadata_json=tx.metadata_json,
            created_at=_as_utc(tx.created_at),
        )

    def get_wallet(self, user: User, account_id: int | None = None) -> DemoWalletOut:
        account = self._resolve_user_demo_account(user, account_id)
        wallet = self.ensure_demo_wallet(user_id=user.id, account_id=account.id)
        self.db.commit()
        self.db.refresh(wallet)
        return self._to_wallet_out(wallet, account)

    def get_balance(self, user: User, account_id: int | None = None) -> WalletBalanceOut:
        w = self.get_wallet(user, account_id)
        return WalletBalanceOut(
            wallet_id=w.id,
            account_id=w.account_id,
            account_type="DEMO",
            currency=w.currency,
            total_balance=w.current_balance,
            available_balance=w.available_balance,
            reserved_balance=w.reserved_balance,
            total_profit=w.total_profit,
            total_loss=w.total_loss,
            net_pnl=w.net_pnl,
            real_funding_enabled=False,
            updated_at=w.updated_at,
        )

    def _count_open_trades(self, account_id: int) -> int:
        count = self.db.scalar(
            select(func.count(Trade.id)).where(
                Trade.account_id == account_id,
                Trade.status.in_(["OPEN", "EXPIRING", "SETTLING"]),
            )
        )
        return int(count or 0)

    def get_summary(self, user: User, account_id: int | None = None) -> WalletSummaryOut:
        account = self._resolve_user_demo_account(user, account_id)
        wallet = self.ensure_demo_wallet(user_id=user.id, account_id=account.id)
        self.db.commit()
        self.db.refresh(wallet)

        wallet_out = self._to_wallet_out(wallet, account)
        txs = list(
            self.db.scalars(
                select(DemoWalletTransaction).where(
                    DemoWalletTransaction.wallet_id == wallet.id,
                    DemoWalletTransaction.status == TX_STATUS_COMPLETED,
                )
            )
        )

        total_credits = Decimal("0.00000000")
        total_debits = Decimal("0.00000000")
        total_reserved = Decimal("0.00000000")
        total_released = Decimal("0.00000000")
        for tx in txs:
            if tx.transaction_type in {TX_INITIAL_DEMO_CREDIT, TX_DEMO_TRADE_PROFIT}:
                total_credits += abs(tx.amount)
            elif tx.transaction_type == TX_ADMIN_DEMO_ADJUSTMENT:
                if tx.amount >= 0:
                    total_credits += tx.amount
                else:
                    total_debits += abs(tx.amount)
            elif tx.transaction_type == TX_DEMO_TRADE_LOSS:
                total_debits += abs(tx.amount)
            elif tx.transaction_type == TX_DEMO_TRADE_RESERVATION:
                total_reserved += abs(tx.amount)
            elif tx.transaction_type == TX_DEMO_TRADE_RELEASE:
                total_released += abs(tx.amount)

        open_trades_count = self._count_open_trades(account.id)
        reset_count = int(
            self.db.scalar(
                select(func.count(DemoWalletResetHistory.id)).where(
                    DemoWalletResetHistory.wallet_id == wallet.id
                )
            )
            or 0
        )

        reset_enabled, max_daily = self._get_reset_config()
        since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
        resets_today = int(
            self.db.scalar(
                select(func.count(DemoWalletResetHistory.id)).where(
                    DemoWalletResetHistory.wallet_id == wallet.id,
                    DemoWalletResetHistory.created_at >= since_24h,
                )
            )
            or 0
        )

        can_reset = True
        block_reason: str | None = None
        if not reset_enabled:
            can_reset = False
            block_reason = "Demo balance resets are currently disabled by administrator policy."
        elif open_trades_count > 0:
            can_reset = False
            block_reason = "Cannot reset virtual demo balance while open trades are active."
        elif resets_today >= max_daily:
            can_reset = False
            block_reason = f"Daily virtual demo reset limit ({max_daily}) reached."

        reconciled, delta = self.reconciler.reconcile_wallet(wallet)
        return WalletSummaryOut(
            wallet=wallet_out,
            total_credits=total_credits.quantize(Decimal("0.00000001")),
            total_debits=total_debits.quantize(Decimal("0.00000001")),
            total_reserved=total_reserved.quantize(Decimal("0.00000001")),
            total_released=total_released.quantize(Decimal("0.00000001")),
            total_profit=wallet_out.total_profit,
            total_loss=wallet_out.total_loss,
            net_pnl=wallet_out.net_pnl,
            open_trades_count=open_trades_count,
            reset_count=reset_count,
            can_reset=can_reset,
            reset_block_reason=block_reason,
            reconciled=reconciled,
            reconciliation_delta=delta,
        )

    def reserve_for_trade(
        self,
        *,
        account_id: int,
        trade_id: int,
        amount: Decimal,
        symbol: str,
        idempotency_key: str,
    ) -> tuple[DemoWallet, DemoWalletTransaction]:
        """Atomically reserve available DEMO funds when a demo trade is opened."""
        existing_tx = self.db.scalar(
            select(DemoWalletTransaction).where(
                DemoWalletTransaction.idempotency_key == idempotency_key
            )
        )
        if existing_tx is not None:
            wallet = self.db.get(DemoWallet, existing_tx.wallet_id)
            assert wallet is not None
            return wallet, existing_tx

        account = self.db.scalar(
            select(Account).where(Account.id == account_id).with_for_update()
        )
        if account is None:
            raise NotFoundException("Account not found.")
        if account.account_type != "DEMO":
            raise ForbiddenException("Real-money wallet mutations are disabled.")

        wallet = self.db.scalar(
            select(DemoWallet)
            .where(DemoWallet.account_id == account_id)
            .with_for_update()
        )
        if wallet is None:
            wallet = self.ensure_demo_wallet(user_id=account.user_id, account_id=account_id)
            wallet = self.db.scalar(
                select(DemoWallet)
                .where(DemoWallet.id == wallet.id)
                .with_for_update()
            )
            assert wallet is not None

        if wallet.available_balance < amount:
            raise ValidationException("Insufficient available virtual demo balance.")

        prev_available = wallet.available_balance
        new_available = (prev_available - amount).quantize(Decimal("0.00000001"))
        wallet.available_balance = new_available
        wallet.reserved_balance = (wallet.reserved_balance + amount).quantize(
            Decimal("0.00000001")
        )
        wallet.current_balance = (
            wallet.available_balance + wallet.reserved_balance
        ).quantize(Decimal("0.00000001"))

        rsv_ref = _new_tx_ref("RSV")
        tx = DemoWalletTransaction(
            wallet_id=wallet.id,
            transaction_reference=rsv_ref,
            transaction_type=TX_DEMO_TRADE_RESERVATION,
            amount=-amount,
            previous_balance=prev_available,
            new_balance=new_available,
            status=TX_STATUS_COMPLETED,
            related_trade_id=trade_id,
            description=f"Reserved {amount:.2f} {wallet.currency} for {symbol} demo trade",
            metadata_json={"symbol": symbol, "trade_id": trade_id},
            idempotency_key=idempotency_key,
        )
        self.db.add(tx)
        self.db.flush()
        self.ledger.post_balanced_journal(
            wallet=wallet,
            user_id=wallet.user_id,
            transaction_reference=rsv_ref,
            transaction_type=TX_DEMO_TRADE_RESERVATION,
            idempotency_key=f"jrn:{idempotency_key}",
            description=tx.description,
            lines=[
                ("AVAILABLE_DEMO", amount, Decimal("0")),
                ("RESERVED_DEMO", Decimal("0"), amount),
            ],
        )
        return wallet, tx

    def settle_trade_result(
        self,
        *,
        account_id: int,
        trade_id: int,
        stake_amount: Decimal,
        profit_loss: Decimal,
        result: str,
        symbol: str,
        idempotency_key: str,
    ) -> tuple[DemoWallet, list[DemoWalletTransaction]]:
        """Consume authoritative settlement result from trading engine and update wallet."""
        wallet = self.db.scalar(
            select(DemoWallet)
            .where(DemoWallet.account_id == account_id)
            .with_for_update()
        )
        if wallet is None:
            account = self.db.get(Account, account_id)
            if account is None:
                raise NotFoundException("Account not found.")
            wallet = self.ensure_demo_wallet(user_id=account.user_id, account_id=account_id)
            wallet = self.db.scalar(
                select(DemoWallet)
                .where(DemoWallet.id == wallet.id)
                .with_for_update()
            )
            assert wallet is not None

        recorded: list[DemoWalletTransaction] = []

        if result in {"WON", "DRAW"}:
            rel_key = f"{idempotency_key}:release"
            existing_rel = self.db.scalar(
                select(DemoWalletTransaction).where(
                    DemoWalletTransaction.idempotency_key == rel_key
                )
            )
            if existing_rel is None:
                prev_avail = wallet.available_balance
                new_avail = (prev_avail + stake_amount).quantize(Decimal("0.00000001"))
                wallet.available_balance = new_avail
                wallet.reserved_balance = max(
                    Decimal("0.00000000"),
                    (wallet.reserved_balance - stake_amount).quantize(
                        Decimal("0.00000001")
                    ),
                )
                wallet.current_balance = (
                    wallet.available_balance + wallet.reserved_balance
                ).quantize(Decimal("0.00000001"))
                rel_ref = _new_tx_ref("REL")
                rel_tx = DemoWalletTransaction(
                    wallet_id=wallet.id,
                    transaction_reference=rel_ref,
                    transaction_type=TX_DEMO_TRADE_RELEASE,
                    amount=stake_amount,
                    previous_balance=prev_avail,
                    new_balance=new_avail,
                    status=TX_STATUS_COMPLETED,
                    related_trade_id=trade_id,
                    description=f"Released {stake_amount:.2f} {wallet.currency} stake from {symbol} ({result})",
                    metadata_json={"symbol": symbol, "result": result},
                    idempotency_key=rel_key,
                )
                self.db.add(rel_tx)
                self.ledger.post_balanced_journal(
                    wallet=wallet,
                    user_id=wallet.user_id,
                    transaction_reference=rel_ref,
                    transaction_type=TX_DEMO_TRADE_RELEASE,
                    idempotency_key=f"jrn:{rel_key}",
                    description=rel_tx.description,
                    lines=[
                        ("RESERVED_DEMO", stake_amount, Decimal("0")),
                        ("AVAILABLE_DEMO", Decimal("0"), stake_amount),
                    ],
                )
                recorded.append(rel_tx)
            else:
                recorded.append(existing_rel)

            if result == "WON" and profit_loss > Decimal("0"):
                win_key = f"{idempotency_key}:profit"
                existing_win = self.db.scalar(
                    select(DemoWalletTransaction).where(
                        DemoWalletTransaction.idempotency_key == win_key
                    )
                )
                if existing_win is None:
                    prev_avail = wallet.available_balance
                    new_avail = (prev_avail + profit_loss).quantize(
                        Decimal("0.00000001")
                    )
                    wallet.available_balance = new_avail
                    wallet.current_balance = (
                        wallet.available_balance + wallet.reserved_balance
                    ).quantize(Decimal("0.00000001"))
                    win_ref = _new_tx_ref("PRF")
                    win_tx = DemoWalletTransaction(
                        wallet_id=wallet.id,
                        transaction_reference=win_ref,
                        transaction_type=TX_DEMO_TRADE_PROFIT,
                        amount=profit_loss,
                        previous_balance=prev_avail,
                        new_balance=new_avail,
                        status=TX_STATUS_COMPLETED,
                        related_trade_id=trade_id,
                        description=f"Demo trade profit +{profit_loss:.2f} {wallet.currency} on {symbol}",
                        metadata_json={"symbol": symbol, "result": result},
                        idempotency_key=win_key,
                    )
                    self.db.add(win_tx)
                    self.ledger.post_balanced_journal(
                        wallet=wallet,
                        user_id=wallet.user_id,
                        transaction_reference=win_ref,
                        transaction_type=TX_DEMO_TRADE_PROFIT,
                        idempotency_key=f"jrn:{win_key}",
                        description=win_tx.description,
                        lines=[
                            ("DEMO_PNL_POOL", profit_loss, Decimal("0")),
                            ("AVAILABLE_DEMO", Decimal("0"), profit_loss),
                        ],
                    )
                    recorded.append(win_tx)
                else:
                    recorded.append(existing_win)
        else:
            loss_key = f"{idempotency_key}:loss"
            existing_loss = self.db.scalar(
                select(DemoWalletTransaction).where(
                    DemoWalletTransaction.idempotency_key == loss_key
                )
            )
            if existing_loss is None:
                prev_total = wallet.current_balance
                wallet.reserved_balance = max(
                    Decimal("0.00000000"),
                    (wallet.reserved_balance - stake_amount).quantize(
                        Decimal("0.00000001")
                    ),
                )
                wallet.current_balance = (
                    wallet.available_balance + wallet.reserved_balance
                ).quantize(Decimal("0.00000001"))
                loss_ref = _new_tx_ref("LSS")
                loss_tx = DemoWalletTransaction(
                    wallet_id=wallet.id,
                    transaction_reference=loss_ref,
                    transaction_type=TX_DEMO_TRADE_LOSS,
                    amount=-stake_amount,
                    previous_balance=prev_total,
                    new_balance=wallet.current_balance,
                    status=TX_STATUS_COMPLETED,
                    related_trade_id=trade_id,
                    description=f"Demo trade loss -{stake_amount:.2f} {wallet.currency} on {symbol}",
                    metadata_json={"symbol": symbol, "result": result},
                    idempotency_key=loss_key,
                )
                self.db.add(loss_tx)
                self.ledger.post_balanced_journal(
                    wallet=wallet,
                    user_id=wallet.user_id,
                    transaction_reference=loss_ref,
                    transaction_type=TX_DEMO_TRADE_LOSS,
                    idempotency_key=f"jrn:{loss_key}",
                    description=loss_tx.description,
                    lines=[
                        ("RESERVED_DEMO", stake_amount, Decimal("0")),
                        ("DEMO_PNL_POOL", Decimal("0"), stake_amount),
                    ],
                )
                recorded.append(loss_tx)
            else:
                recorded.append(existing_loss)

        self.db.flush()
        return wallet, recorded

    def reset_demo_balance(
        self,
        user: User,
        *,
        reason: str,
        account_id: int | None = None,
        ip_address: str | None = None,
    ) -> DemoResetResponse:
        account = self._resolve_user_demo_account(user, account_id)
        locked_account = self.db.scalar(
            select(Account).where(Account.id == account.id).with_for_update()
        )
        assert locked_account is not None
        wallet = self.ensure_demo_wallet(user_id=user.id, account_id=locked_account.id)
        locked_wallet = self.db.scalar(
            select(DemoWallet).where(DemoWallet.id == wallet.id).with_for_update()
        )
        assert locked_wallet is not None

        reset_enabled, max_daily = self._get_reset_config()
        if not reset_enabled:
            raise ForbiddenException("Demo balance resets are disabled by policy.")

        if self._count_open_trades(locked_account.id) > 0:
            raise ConflictException(
                "Cannot reset virtual demo balance while open trades are active."
            )

        since_24h = datetime.now(timezone.utc) - timedelta(hours=24)
        resets_today = int(
            self.db.scalar(
                select(func.count(DemoWalletResetHistory.id)).where(
                    DemoWalletResetHistory.wallet_id == locked_wallet.id,
                    DemoWalletResetHistory.created_at >= since_24h,
                )
            )
            or 0
        )
        if resets_today >= max_daily:
            raise ConflictException(
                f"Daily virtual demo reset limit ({max_daily}) reached."
            )

        reset_amount = self._get_configured_initial_balance()
        prev_balance = locked_wallet.current_balance
        delta = (reset_amount - prev_balance).quantize(Decimal("0.00000001"))

        locked_account.balance = reset_amount
        locked_wallet.available_balance = reset_amount
        locked_wallet.reserved_balance = Decimal("0.00000000")
        locked_wallet.current_balance = reset_amount

        tx_ref = _new_tx_ref("RST")
        self.db.add(
            DemoWalletTransaction(
                wallet_id=locked_wallet.id,
                transaction_reference=tx_ref,
                transaction_type=TX_DEMO_BALANCE_RESET,
                amount=delta,
                previous_balance=prev_balance,
                new_balance=reset_amount,
                status=TX_STATUS_COMPLETED,
                related_trade_id=None,
                description=f"Virtual demo balance reset: {reason}",
                metadata_json={"reason": reason, "reset_to": str(reset_amount)},
                idempotency_key=f"reset:{locked_wallet.id}:{uuid4().hex}",
            )
        )
        self.db.add(
            DemoWalletResetHistory(
                wallet_id=locked_wallet.id,
                previous_balance=prev_balance,
                reset_balance=reset_amount,
                reason=reason,
            )
        )
        self.audit_repo.log(
            actor_user_id=user.id,
            action="wallet.demo_reset",
            resource_type="demo_wallet",
            resource_id=str(locked_wallet.id),
            ip_address=ip_address,
            details={
                "previous_balance": str(prev_balance),
                "reset_balance": str(reset_amount),
                "reason": reason,
            },
        )
        if delta != Decimal("0"):
            rst_lines = (
                [
                    ("SYSTEM_VIRTUAL_TREASURY", delta, Decimal("0")),
                    ("AVAILABLE_DEMO", Decimal("0"), delta),
                ]
                if delta > Decimal("0")
                else [
                    ("AVAILABLE_DEMO", abs(delta), Decimal("0")),
                    ("SYSTEM_VIRTUAL_TREASURY", Decimal("0"), abs(delta)),
                ]
            )
            self.ledger.post_balanced_journal(
                wallet=locked_wallet,
                user_id=user.id,
                transaction_reference=tx_ref,
                transaction_type=TX_DEMO_BALANCE_RESET,
                idempotency_key=f"jrn:{tx_ref}",
                description=f"Virtual demo balance reset: {reason}",
                lines=rst_lines,
            )
        self.db.commit()
        self.db.refresh(locked_wallet)
        self.db.refresh(locked_account)

        return DemoResetResponse(
            wallet=self._to_wallet_out(locked_wallet, locked_account),
            previous_balance=prev_balance,
            reset_balance=reset_amount,
            transaction_reference=tx_ref,
            reset_at=datetime.now(timezone.utc),
        )

    def admin_adjust_demo_balance(
        self,
        admin_user: User,
        *,
        wallet_id: int,
        amount: Decimal,
        reason: str,
        ip_address: str | None = None,
    ) -> WalletTransactionOut:
        wallet = self.db.scalar(
            select(DemoWallet).where(DemoWallet.id == wallet_id).with_for_update()
        )
        if wallet is None:
            raise NotFoundException("Demo wallet not found.")
        account = self.db.scalar(
            select(Account).where(Account.id == wallet.account_id).with_for_update()
        )
        if account is None or account.account_type != "DEMO":
            raise ForbiddenException("Adjustments are restricted to DEMO wallets.")

        new_available = (wallet.available_balance + amount).quantize(Decimal("0.00000001"))
        if new_available < Decimal("0"):
            raise ValidationException("Adjustment would result in negative available balance.")

        prev_available = wallet.available_balance
        wallet.available_balance = new_available
        wallet.current_balance = (
            wallet.available_balance + wallet.reserved_balance
        ).quantize(Decimal("0.00000001"))
        account.balance = new_available

        adj_ref = _new_tx_ref("ADJ")
        self.db.add(
            DemoWalletAdjustment(
                wallet_id=wallet.id,
                adjustment_reference=adj_ref,
                adjustment_type="CREDIT" if amount >= 0 else "DEBIT",
                amount=amount,
                reason=reason,
                performed_by=admin_user.id,
            )
        )
        tx = DemoWalletTransaction(
            wallet_id=wallet.id,
            transaction_reference=adj_ref,
            transaction_type=TX_ADMIN_DEMO_ADJUSTMENT,
            amount=amount,
            previous_balance=prev_available,
            new_balance=new_available,
            status=TX_STATUS_COMPLETED,
            related_trade_id=None,
            description=f"Admin demo adjustment: {reason}",
            metadata_json={"performed_by": admin_user.id, "reason": reason},
            idempotency_key=f"adj:{wallet.id}:{uuid4().hex}",
        )
        self.db.add(tx)
        self.audit_repo.log(
            actor_user_id=admin_user.id,
            action="wallet.admin_adjustment",
            resource_type="demo_wallet",
            resource_id=str(wallet.id),
            ip_address=ip_address,
            details={"amount": str(amount), "reason": reason, "reference": adj_ref},
        )
        adj_lines = (
            [
                ("SYSTEM_VIRTUAL_TREASURY", amount, Decimal("0")),
                ("AVAILABLE_DEMO", Decimal("0"), amount),
            ]
            if amount > Decimal("0")
            else [
                ("AVAILABLE_DEMO", abs(amount), Decimal("0")),
                ("SYSTEM_VIRTUAL_TREASURY", Decimal("0"), abs(amount)),
            ]
        )
        self.ledger.post_balanced_journal(
            wallet=wallet,
            user_id=wallet.user_id,
            transaction_reference=adj_ref,
            transaction_type=TX_ADMIN_DEMO_ADJUSTMENT,
            idempotency_key=f"jrn:{adj_ref}",
            description=tx.description,
            lines=adj_lines,
        )
        self.db.commit()
        self.db.refresh(tx)
        return self._to_tx_out(tx)

    def _build_tx_query(
        self,
        wallet_id: int,
        *,
        scope: WalletFilterScope = "ALL",
        tx_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ):
        stmt = select(DemoWalletTransaction).where(
            DemoWalletTransaction.wallet_id == wallet_id
        )
        if scope == "CREDITS":
            stmt = stmt.where(
                or_(
                    DemoWalletTransaction.transaction_type.in_(CREDIT_TX_TYPES),
                    DemoWalletTransaction.amount > 0,
                )
            )
        elif scope == "DEBITS":
            stmt = stmt.where(
                or_(
                    DemoWalletTransaction.transaction_type.in_(DEBIT_TX_TYPES),
                    DemoWalletTransaction.amount < 0,
                )
            )
        elif scope == "TRADE_ACTIVITY":
            stmt = stmt.where(
                DemoWalletTransaction.transaction_type.in_(TRADE_ACTIVITY_TX_TYPES)
            )
        elif scope == "PROFIT":
            stmt = stmt.where(
                DemoWalletTransaction.transaction_type == TX_DEMO_TRADE_PROFIT
            )
        elif scope == "LOSS":
            stmt = stmt.where(
                DemoWalletTransaction.transaction_type == TX_DEMO_TRADE_LOSS
            )

        if tx_type:
            stmt = stmt.where(DemoWalletTransaction.transaction_type == tx_type)
        if status:
            stmt = stmt.where(DemoWalletTransaction.status == status)
        if date_from:
            stmt = stmt.where(DemoWalletTransaction.created_at >= date_from)
        if date_to:
            stmt = stmt.where(DemoWalletTransaction.created_at <= date_to)
        if search and search.strip():
            term = f"%{search.strip()}%"
            filters = [
                DemoWalletTransaction.transaction_reference.ilike(term),
                DemoWalletTransaction.transaction_type.ilike(term),
                DemoWalletTransaction.description.ilike(term),
            ]
            if search.strip().isdigit():
                filters.append(
                    DemoWalletTransaction.related_trade_id == int(search.strip())
                )
            stmt = stmt.where(or_(*filters))
        return stmt

    def list_transactions(
        self,
        user: User,
        *,
        account_id: int | None = None,
        page: int = 1,
        page_size: int = 20,
        scope: WalletFilterScope = "ALL",
        tx_type: str | None = None,
        status: str | None = None,
        search: str | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
    ) -> WalletTransactionListResponse:
        account = self._resolve_user_demo_account(user, account_id)
        wallet = self.ensure_demo_wallet(user_id=user.id, account_id=account.id)
        self.db.commit()

        base_stmt = self._build_tx_query(
            wallet.id,
            scope=scope,
            tx_type=tx_type,
            status=status,
            search=search,
            date_from=date_from,
            date_to=date_to,
        )
        total = int(
            self.db.scalar(
                select(func.count()).select_from(base_stmt.subquery())
            )
            or 0
        )
        offset = (page - 1) * page_size
        rows = list(
            self.db.scalars(
                base_stmt.order_by(DemoWalletTransaction.id.desc())
                .offset(offset)
                .limit(page_size)
            )
        )
        total_pages = max(1, math.ceil(total / page_size))
        return WalletTransactionListResponse(
            items=[self._to_tx_out(row) for row in rows],
            total=total,
            page=page,
            page_size=page_size,
            total_pages=total_pages,
        )

    def get_transaction_detail(
        self, user: User, transaction_id: int
    ) -> WalletTransactionOut:
        tx = self.db.get(DemoWalletTransaction, transaction_id)
        if tx is None:
            raise NotFoundException("Wallet transaction not found.")
        wallet = self.db.get(DemoWallet, tx.wallet_id)
        if wallet is None or wallet.user_id != user.id:
            raise ForbiddenException("You are not authorized to view this transaction.")
        return self._to_tx_out(tx)

    def _range_start(self, range_key: AnalyticsRange) -> datetime | None:
        now = datetime.now(timezone.utc)
        if range_key == "7d":
            return now - timedelta(days=7)
        if range_key == "30d":
            return now - timedelta(days=30)
        if range_key == "90d":
            return now - timedelta(days=90)
        return None

    def get_balance_history(
        self,
        user: User,
        *,
        range_key: AnalyticsRange = "30d",
        account_id: int | None = None,
    ) -> list[BalanceHistoryPoint]:
        account = self._resolve_user_demo_account(user, account_id)
        wallet = self.ensure_demo_wallet(user_id=user.id, account_id=account.id)
        self.db.commit()

        start_dt = self._range_start(range_key)
        stmt = (
            select(DemoWalletTransaction)
            .where(
                DemoWalletTransaction.wallet_id == wallet.id,
                DemoWalletTransaction.status == TX_STATUS_COMPLETED,
            )
            .order_by(DemoWalletTransaction.id.asc())
        )
        all_txs = list(self.db.scalars(stmt))

        avail = Decimal("0.00000000")
        rsv = Decimal("0.00000000")
        points: list[BalanceHistoryPoint] = []
        for tx in all_txs:
            if tx.transaction_type == TX_INITIAL_DEMO_CREDIT:
                avail += tx.amount
            elif tx.transaction_type == TX_DEMO_TRADE_RESERVATION:
                s = abs(tx.amount)
                avail -= s
                rsv += s
            elif tx.transaction_type == TX_DEMO_TRADE_RELEASE:
                s = abs(tx.amount)
                avail += s
                rsv = max(Decimal("0.00000000"), rsv - s)
            elif tx.transaction_type == TX_DEMO_TRADE_PROFIT:
                avail += tx.amount
            elif tx.transaction_type == TX_DEMO_TRADE_LOSS:
                s = abs(tx.amount)
                rsv = max(Decimal("0.00000000"), rsv - s)
            elif tx.transaction_type == TX_DEMO_BALANCE_RESET:
                avail = tx.new_balance
                rsv = Decimal("0.00000000")
            elif tx.transaction_type == TX_ADMIN_DEMO_ADJUSTMENT:
                avail += tx.amount

            tx_ts = _as_utc(tx.created_at)
            if start_dt is None or tx_ts >= start_dt:
                points.append(
                    BalanceHistoryPoint(
                        timestamp=tx_ts,
                        balance=(avail + rsv).quantize(Decimal("0.00000001")),
                        available_balance=avail.quantize(Decimal("0.00000001")),
                        reserved_balance=rsv.quantize(Decimal("0.00000001")),
                        transaction_type=tx.transaction_type,
                        transaction_reference=tx.transaction_reference,
                    )
                )
        return points

    def get_analytics(
        self,
        user: User,
        *,
        range_key: AnalyticsRange = "30d",
        account_id: int | None = None,
    ) -> WalletAnalyticsOut:
        account = self._resolve_user_demo_account(user, account_id)
        wallet = self.ensure_demo_wallet(user_id=user.id, account_id=account.id)
        self.db.commit()
        self.db.refresh(wallet)

        start_dt = self._range_start(range_key)
        stmt = select(DemoWalletTransaction).where(
            DemoWalletTransaction.wallet_id == wallet.id,
            DemoWalletTransaction.status == TX_STATUS_COMPLETED,
        )
        if start_dt is not None:
            stmt = stmt.where(DemoWalletTransaction.created_at >= start_dt)
        txs = list(self.db.scalars(stmt.order_by(DemoWalletTransaction.id.asc())))

        total_credits = Decimal("0.00000000")
        total_reserved_vol = Decimal("0.00000000")
        total_profits = Decimal("0.00000000")
        total_losses = Decimal("0.00000000")
        for tx in txs:
            if tx.transaction_type in {TX_INITIAL_DEMO_CREDIT, TX_DEMO_TRADE_PROFIT}:
                total_credits += abs(tx.amount)
            if tx.transaction_type == TX_DEMO_TRADE_RESERVATION:
                total_reserved_vol += abs(tx.amount)
            if tx.transaction_type == TX_DEMO_TRADE_PROFIT:
                total_profits += abs(tx.amount)
            if tx.transaction_type == TX_DEMO_TRADE_LOSS:
                total_losses += abs(tx.amount)

        history = self.get_balance_history(
            user, range_key=range_key, account_id=account.id
        )
        return WalletAnalyticsOut(
            range=range_key,
            currency=wallet.currency,
            current_balance=wallet.current_balance,
            available_balance=wallet.available_balance,
            reserved_balance=wallet.reserved_balance,
            total_credits=total_credits.quantize(Decimal("0.00000001")),
            total_reserved_volume=total_reserved_vol.quantize(Decimal("0.00000001")),
            total_profits=total_profits.quantize(Decimal("0.00000001")),
            total_losses=total_losses.quantize(Decimal("0.00000001")),
            net_pnl=(total_profits - total_losses).quantize(Decimal("0.00000001")),
            transaction_count=len(txs),
            history=history,
        )

    def get_statement_preview(
        self,
        user: User,
        *,
        account_id: int | None = None,
        date_from: datetime | None = None,
        date_to: datetime | None = None,
        tx_type: str | None = None,
    ) -> StatementPreviewOut:
        account = self._resolve_user_demo_account(user, account_id)
        wallet = self.ensure_demo_wallet(user_id=user.id, account_id=account.id)
        self.db.commit()
        self.db.refresh(wallet)

        stmt = self._build_tx_query(
            wallet.id,
            tx_type=tx_type,
            date_from=date_from,
            date_to=date_to,
        ).order_by(DemoWalletTransaction.id.asc())
        rows = list(self.db.scalars(stmt))

        opening = rows[0].previous_balance if rows else wallet.initial_balance
        closing = rows[-1].new_balance if rows else wallet.current_balance
        total_profit = sum(
            (abs(r.amount) for r in rows if r.transaction_type == TX_DEMO_TRADE_PROFIT),
            Decimal("0.00000000"),
        )
        total_loss = sum(
            (abs(r.amount) for r in rows if r.transaction_type == TX_DEMO_TRADE_LOSS),
            Decimal("0.00000000"),
        )

        return StatementPreviewOut(
            account_reference=account.account_number,
            currency=wallet.currency,
            generated_at=datetime.now(timezone.utc),
            opening_balance=opening.quantize(Decimal("0.00000001")),
            closing_balance=closing.quantize(Decimal("0.00000001")),
            total_profit=total_profit.quantize(Decimal("0.00000001")),
            total_loss=total_loss.quantize(Decimal("0.00000001")),
            net_pnl=(total_profit - total_loss).quantize(Decimal("0.00000001")),
            transaction_count=len(rows),
            transactions=[self._to_tx_out(r) for r in rows],
        )
