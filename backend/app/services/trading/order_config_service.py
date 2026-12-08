"""PRD 08 order configuration, server-side preview validation, and demo handoff service."""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    ForbiddenException,
    NotFoundException,
    ValidationException,
)
from app.models.account import Account
from app.models.market import Asset
from app.models.trading import DemoOrderRequest
from app.models.user import User
from app.repositories.account_repository import AccountRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.market_repository import MarketRepository
from app.schemas.account import AccountOut
from app.schemas.trading import (
    AssetPayoutOut,
    AssetTradeConfigOut,
    CreateTradeRequest,
    DemoOrderHandoffOut,
    OrderPreviewOut,
    OrderPreviewRequest,
    TradingAccountOut,
)
from app.services.market_data.market_data_service import MarketDataService
from app.services.trading.payout_service import MONEY_QUANT, PayoutService
from app.services.trading.trade_service import TradeService, _to_trade_out

REAL_BLOCKED_REASON = (
    "Live real-money trading is disabled until regulatory authorization and an approved execution provider are configured."
)
PAYOUT_DISCLAIMER = (
    "Potential profits and returns are illustrative estimates based on configured payout rates and are not guaranteed."
)


class OrderConfigurationService:
    """Server-authoritative order configuration, payout resolution, validation, and handoff."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.market_repo = MarketRepository(db)
        self.account_repo = AccountRepository(db)
        self.payout_service = PayoutService(db)
        self.market_data = MarketDataService(db)
        self.audit_repo = AuditRepository(db)

    def get_trading_account_summary(self, user: User) -> TradingAccountOut:
        settings = get_settings()
        accounts = self.account_repo.list_user_accounts(user.id)
        active = self.account_repo.get_active_account(user.id)
        demo = self.account_repo.get_user_account_by_type(user.id, "DEMO")
        return TradingAccountOut(
            has_active_account=active is not None,
            active_account=AccountOut.model_validate(active) if active else None,
            demo_account=AccountOut.model_validate(demo) if demo else None,
            real_account_enabled=settings.real_trading_enabled,
            real_trading_blocked_reason=REAL_BLOCKED_REASON,
            accounts=[AccountOut.model_validate(a) for a in accounts],
        )

    def get_asset_configuration(self, asset_id: int) -> AssetTradeConfigOut:
        asset = self.market_repo.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Asset {asset_id} not found.")

        expiries = asset.supported_expiry_options or [60, 120, 300]
        payout: Decimal | None = asset.payout_percentage
        min_amt = asset.min_trade_amount
        max_amt = asset.max_trade_amount
        draw_policy = "REFUND_STAKE"
        payout_available = False

        try:
            payout, min_amt, max_amt, draw_policy = self.payout_service.get_contract_rules(
                asset,
                market_type=asset.market_type,
                account_type="DEMO",
                expiry_duration=expiries[0],
            )
            payout_available = payout is not None and payout > Decimal("0")
        except ValidationException:
            payout = None
            payout_available = False

        return AssetTradeConfigOut(
            asset_id=asset.id,
            symbol=asset.symbol,
            display_name=asset.display_name,
            category_code=asset.category.code if asset.category else None,
            market_type="OTC" if asset.market_type == "OTC" else "LIVE",
            is_tradable=asset.is_tradable,
            status=asset.status,
            supported_expiries=expiries,
            payout_percentage=payout if payout_available else None,
            payout_available=payout_available,
            minimum_amount=min_amt,
            maximum_amount=max_amt,
            amount_precision=2,
            suggested_amounts=[100, 250, 500, 1000],
            draw_policy=draw_policy,
            payout_note=(
                PAYOUT_DISCLAIMER if payout_available else "Payout unavailable for this instrument."
            ),
        )

    def get_asset_payout(
        self,
        asset_id: int,
        *,
        account_type: str = "DEMO",
        expiry_seconds: int | None = None,
        market_mode: str | None = None,
    ) -> AssetPayoutOut:
        asset = self.market_repo.get_asset_by_id(asset_id)
        if asset is None:
            raise NotFoundException(f"Asset {asset_id} not found.")

        normalized_mode: str = "OTC" if asset.market_type == "OTC" else "LIVE"
        if market_mode is not None and market_mode != normalized_mode:
            raise ValidationException(
                f"Market mode mismatch: {asset.symbol} belongs to {normalized_mode} market."
            )

        expiries = asset.supported_expiry_options or [60, 120, 300]
        target_expiry = expiry_seconds if expiry_seconds is not None else expiries[0]
        if expiry_seconds is not None and expiry_seconds not in expiries:
            return AssetPayoutOut(
                asset_id=asset.id,
                symbol=asset.symbol,
                market_mode="OTC" if normalized_mode == "OTC" else "LIVE",
                account_type="REAL" if account_type == "REAL" else "DEMO",
                expiry_seconds=target_expiry,
                payout_available=False,
                payout_percentage=None,
                message=f"Selected expiry {target_expiry}s is not supported for {asset.symbol}.",
            )

        if account_type == "REAL":
            return AssetPayoutOut(
                asset_id=asset.id,
                symbol=asset.symbol,
                market_mode="OTC" if normalized_mode == "OTC" else "LIVE",
                account_type="REAL",
                expiry_seconds=target_expiry,
                payout_available=False,
                payout_percentage=None,
                message=REAL_BLOCKED_REASON,
            )

        try:
            payout_pct, _min, _max, draw_policy = self.payout_service.get_contract_rules(
                asset,
                market_type=asset.market_type,
                account_type="DEMO",
                expiry_duration=target_expiry,
            )
            return AssetPayoutOut(
                asset_id=asset.id,
                symbol=asset.symbol,
                market_mode="OTC" if normalized_mode == "OTC" else "LIVE",
                account_type="DEMO",
                expiry_seconds=target_expiry,
                payout_available=True,
                payout_percentage=payout_pct,
                draw_policy=draw_policy,
                message=f"Configured {payout_pct}% demo payout for {asset.symbol} ({normalized_mode}).",
            )
        except ValidationException as exc:
            return AssetPayoutOut(
                asset_id=asset.id,
                symbol=asset.symbol,
                market_mode="OTC" if normalized_mode == "OTC" else "LIVE",
                account_type="DEMO",
                expiry_seconds=target_expiry,
                payout_available=False,
                payout_percentage=None,
                message=exc.message or "Payout unavailable",
            )

    async def preview_order(
        self,
        user: User,
        payload: OrderPreviewRequest,
    ) -> OrderPreviewOut:
        settings = get_settings()
        errors: list[str] = []

        asset = self.market_repo.get_asset_by_id(payload.asset_id)
        if asset is None or not asset.is_active:
            raise NotFoundException("Instrument not found or inactive.")

        asset_mode: str = "OTC" if asset.market_type == "OTC" else "LIVE"
        if payload.market_mode != asset_mode:
            errors.append(
                f"Market mode mismatch: {asset.symbol} is configured for {asset_mode}, not {payload.market_mode}."
            )
        if not asset.is_tradable or asset.status != "ACTIVE":
            errors.append(
                f"Trading is temporarily unavailable: {asset.symbol} is {asset.status}."
            )

        account: Account | None = None
        if payload.account_id is not None:
            account = self.db.scalar(
                select(Account).where(Account.id == payload.account_id)
            )
            if account is None:
                raise NotFoundException("Trading account not found.")
            if account.user_id != user.id:
                raise ForbiddenException("You are not authorized to access this account.")
        else:
            account = self.account_repo.get_active_account(user.id)

        account_type: str = "REAL" if (account and account.account_type == "REAL") else "DEMO"
        currency = account.currency if account else "USD"
        available_balance = account.balance if account else None

        if account is None:
            errors.append("No active demo account found. Initialize a demo account first.")
        elif account.status != "ACTIVE":
            errors.append("Selected trading account is not active.")
        elif account.account_type == "REAL" or (not settings.real_trading_enabled and account.account_type != "DEMO"):
            errors.append(REAL_BLOCKED_REASON)

        supported_expiries = asset.supported_expiry_options or [60, 120, 300]
        if payload.expiry_seconds not in supported_expiries:
            errors.append("Selected expiry is not supported.")

        min_amt = asset.min_trade_amount
        max_amt = asset.max_trade_amount
        payout_pct: Decimal | None = None
        payout_available = False

        try:
            payout_pct, min_amt, max_amt, _draw = self.payout_service.get_contract_rules(
                asset,
                market_type=asset.market_type,
                account_type="DEMO",
                expiry_duration=payload.expiry_seconds
                if payload.expiry_seconds in supported_expiries
                else supported_expiries[0],
            )
            payout_available = payout_pct is not None and payout_pct > Decimal("0")
        except ValidationException:
            payout_pct = None
            payout_available = False
            errors.append("Payout information is unavailable.")

        if payload.amount <= Decimal("0"):
            errors.append("Enter a valid trade amount.")
        else:
            normalized_exp = payload.amount.normalize().as_tuple().exponent
            if isinstance(normalized_exp, int) and normalized_exp < -2:
                errors.append("Trade amount cannot exceed 2 decimal places.")
            if payload.amount < min_amt or payload.amount > max_amt:
                errors.append(
                    f"Trade amount must be between {min_amt} and {max_amt} {currency}."
                )
            if (
                account is not None
                and account.account_type == "DEMO"
                and account.balance < payload.amount
            ):
                errors.append("Insufficient demo balance.")

        # Authoritative quote & freshness inspection (no fabricated prices)
        ref_price: Decimal | None = None
        market_ts = None
        quote_status = "UNAVAILABLE"
        is_quote_fresh = False

        try:
            session_info = self.market_data.get_asset_status(asset.id)
            if session_info.session_status == "CLOSED":
                errors.append(f"Market is closed for {asset.symbol}.")
            quote = await self.market_data.get_latest_quote(
                asset.id, market_type=asset.market_type
            )
            ref_price = quote.price
            market_ts = quote.timestamp
            quote_status = quote.status
            is_quote_fresh = (
                quote.price is not None
                and quote.timestamp is not None
                and not quote.is_stale
                and quote.status not in {"STALE", "DISCONNECTED", "UNAVAILABLE"}
            )
            if quote.price is None or quote.timestamp is None:
                errors.append(quote.message or "Market data temporarily unavailable.")
            elif not is_quote_fresh:
                errors.append("Market data quote is stale or temporarily unavailable.")
        except Exception:  # noqa: BLE001
            errors.append("Market data temporarily unavailable.")

        potential_profit: Decimal | None = None
        potential_return: Decimal | None = None
        if payout_available and payout_pct is not None and payload.amount > Decimal("0"):
            potential_profit = (
                payload.amount * payout_pct / Decimal("100")
            ).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
            potential_return = (payload.amount + potential_profit).quantize(
                MONEY_QUANT, rounding=ROUND_HALF_UP
            )

        is_valid = len(errors) == 0
        can_execute_demo = is_valid and account_type == "DEMO" and payout_available and is_quote_fresh

        return OrderPreviewOut(
            valid=is_valid,
            can_execute_demo=can_execute_demo,
            blocking_reason=errors[0] if errors else None,
            validation_errors=errors,
            asset_id=asset.id,
            asset_symbol=asset.symbol,
            asset_name=asset.display_name,
            category_code=asset.category.code if asset.category else None,
            market_mode="OTC" if asset_mode == "OTC" else "LIVE",
            account_id=account.id if account else None,
            account_type="REAL" if account_type == "REAL" else "DEMO",
            currency=currency,
            available_balance=available_balance,
            direction="PUT" if payload.direction == "PUT" else "CALL",
            amount=payload.amount,
            expiry_seconds=payload.expiry_seconds,
            reference_price=ref_price,
            market_data_timestamp=market_ts,
            quote_status=quote_status,
            is_quote_fresh=is_quote_fresh,
            payout_available=payout_available,
            payout_percentage=payout_pct,
            potential_profit=potential_profit,
            potential_return=potential_return,
            disclaimer=PAYOUT_DISCLAIMER,
        )

    async def handoff_demo_order(
        self,
        user: User,
        payload: CreateTradeRequest,
        *,
        ip_address: str | None = None,
    ) -> DemoOrderHandoffOut:
        """Validate, record audited demo order request, and hand off to PRD 09 TradeService."""
        existing_req = self.db.scalar(
            select(DemoOrderRequest).where(
                DemoOrderRequest.account_id == payload.account_id,
                DemoOrderRequest.idempotency_key == payload.idempotency_key,
            )
        )
        if existing_req is not None:
            if existing_req.user_id != user.id:
                raise ForbiddenException("Unauthorized account access.")
            trade_out = TradeService(self.db).get_trade_detail(
                user, existing_req.trade_id
            )
            return DemoOrderHandoffOut(
                order_request_id=existing_req.id,
                idempotency_key=existing_req.idempotency_key,
                status=existing_req.status,
                message="Existing demo order returned idempotently.",
                trade=trade_out,
            )

        trade_out = await TradeService(self.db).place_trade(
            user, payload, ip_address=ip_address
        )

        profit = (
            trade_out.amount * trade_out.payout_percentage / Decimal("100")
        ).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
        total_ret = (trade_out.amount + profit).quantize(
            MONEY_QUANT, rounding=ROUND_HALF_UP
        )

        order_req = DemoOrderRequest(
            user_id=user.id,
            account_id=trade_out.account_id,
            asset_id=trade_out.asset_id,
            market_mode=trade_out.market_type,
            direction=trade_out.direction,
            amount=trade_out.amount,
            expiry_seconds=trade_out.expiry_duration,
            reference_price=trade_out.entry_price,
            payout_percentage=trade_out.payout_percentage,
            potential_profit=profit,
            potential_return=total_ret,
            idempotency_key=payload.idempotency_key,
            status="HANDED_OFF",
            trade_id=trade_out.id,
        )
        self.db.add(order_req)
        self.db.flush()
        self.audit_repo.log(
            actor_user_id=user.id,
            action="DEMO_ORDER_HANDED_OFF",
            resource_type="demo_order_request",
            resource_id=str(order_req.id),
            ip_address=ip_address,
            details={
                "trade_id": trade_out.public_trade_id,
                "asset_id": trade_out.asset_id,
                "market_mode": trade_out.market_type,
                "direction": trade_out.direction,
                "amount": str(trade_out.amount),
                "expiry_seconds": trade_out.expiry_duration,
                "payout_percentage": str(trade_out.payout_percentage),
            },
        )
        self.db.commit()
        self.db.refresh(order_req)

        return DemoOrderHandoffOut(
            order_request_id=order_req.id,
            idempotency_key=order_req.idempotency_key,
            status=order_req.status,
            message=f"Demo order handed off to execution engine ({trade_out.public_trade_id}).",
            trade=trade_out,
        )
