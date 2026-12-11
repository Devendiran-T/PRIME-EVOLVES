"""Server-side trade request validation service."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import (
    ForbiddenException,
    NotFoundException,
    ValidationException,
)
from app.models.account import Account
from app.models.market import Asset, ProviderAsset
from app.models.user import User
from app.repositories.market_repository import MarketRepository
from app.schemas.trading import CreateTradeRequest
from app.services.trading.payout_service import PayoutService


class TradeValidationService:
    """Validates account ownership, DEMO-only rules, asset availability, limits, and balance."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.market_repo = MarketRepository(db)
        self.payout_service = PayoutService(db)

    def validate_trade_request(
        self,
        user: User,
        payload: CreateTradeRequest,
    ) -> tuple[Account, Asset, ProviderAsset, Decimal, str]:
        """Return (account, asset, primary_mapping, payout_percentage, draw_policy)."""
        settings = get_settings()

        account = self.db.scalar(
            select(Account).where(Account.id == payload.account_id)
        )
        if account is None:
            raise NotFoundException("Trading account not found.")
        if account.user_id != user.id:
            raise ForbiddenException("You are not authorized to trade on this account.")
        if account.status != "ACTIVE":
            raise ForbiddenException("Trading account is not active.")
        if account.account_type == "REAL" or not settings.real_trading_enabled and account.account_type != "DEMO":
            raise ForbiddenException(
                "Real-money trading is disabled pending regulatory authorization."
            )
        if account.account_type != "DEMO":
            raise ForbiddenException("Only DEMO accounts are permitted.")

        asset = self.market_repo.get_asset_by_id(payload.asset_id)
        if asset is None or not asset.is_active:
            raise NotFoundException("Instrument not found or inactive.")
        if not asset.is_tradable or asset.status != "ACTIVE":
            raise ValidationException(
                f"Instrument {asset.symbol} is currently {asset.status} and unavailable for trading."
            )
        if asset.market_type != payload.market_type:
            raise ValidationException(
                f"Market type mismatch: {asset.symbol} is {asset.market_type}, not {payload.market_type}."
            )

        primary_mapping = next(
            (m for m in asset.provider_mappings if m.is_primary and m.provider),
            None,
        )
        if primary_mapping is None or primary_mapping.provider is None:
            raise ValidationException(
                f"No market data provider configured for {asset.symbol}."
            )

        if payload.client_request_timestamp is not None:
            req_ts = (
                payload.client_request_timestamp.astimezone(timezone.utc)
                if payload.client_request_timestamp.tzinfo
                else payload.client_request_timestamp.replace(tzinfo=timezone.utc)
            )
            drift_sec = abs((datetime.now(timezone.utc) - req_ts).total_seconds())
            if drift_sec > 30:
                raise ValidationException(
                    "Trade request timestamp is stale or out of sync with server clock."
                )

        supported_expiries = asset.supported_expiry_options or [60, 120, 300]
        if payload.expiry_mode == "CLOCK":
            if 60 not in supported_expiries:
                raise ValidationException(
                    f"Clock-based 1m expiry mode is not supported for {asset.symbol}."
                )
            rule_duration = 60
        else:
            if payload.expiry_seconds not in supported_expiries:
                raise ValidationException(
                    f"Unsupported expiry {payload.expiry_seconds}s for {asset.symbol}. Allowed: {supported_expiries}"
                )
            rule_duration = payload.expiry_seconds

        payout_pct, min_amt, max_amt, draw_policy = (
            self.payout_service.get_contract_rules(
                asset,
                market_type=asset.market_type,
                account_type=account.account_type,
                expiry_duration=rule_duration,
            )
        )

        if payload.amount <= Decimal("0"):
            raise ValidationException("Trade amount must be greater than zero.")
        normalized_exp = payload.amount.normalize().as_tuple().exponent
        if isinstance(normalized_exp, int) and normalized_exp < -2:
            raise ValidationException("Trade amount cannot exceed 2 decimal places.")
        if payload.amount < min_amt or payload.amount > max_amt:
            raise ValidationException(
                f"Trade amount must be between {min_amt} and {max_amt} {account.currency}."
            )
        if account.balance < payload.amount:
            raise ValidationException("Insufficient demo account balance.")

        return account, asset, primary_mapping, payout_pct, draw_policy
