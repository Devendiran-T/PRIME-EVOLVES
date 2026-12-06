"""Decimal-safe payout configuration and settlement return calculation."""

from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.exceptions import ValidationException
from app.models.market import Asset
from app.models.trading import TradeContractConfig

MONEY_QUANT = Decimal("0.00000001")


class PayoutService:
    """Resolves backend contract payout rules and computes exact Decimal returns."""

    def __init__(self, db: Session) -> None:
        self.db = db

    def get_contract_rules(
        self,
        asset: Asset,
        *,
        market_type: str,
        account_type: str,
        expiry_duration: int,
    ) -> tuple[Decimal, Decimal, Decimal, str]:
        """Return (payout_percentage, min_amount, max_amount, draw_policy)."""
        cfg = self.db.scalar(
            select(TradeContractConfig).where(
                TradeContractConfig.asset_id == asset.id,
                TradeContractConfig.market_type == market_type,
                TradeContractConfig.account_type == account_type,
                TradeContractConfig.expiry_duration == expiry_duration,
            )
        )
        if cfg is not None:
            if not cfg.enabled:
                raise ValidationException("This contract configuration is currently disabled.")
            return (
                cfg.payout_percentage,
                cfg.minimum_amount,
                cfg.maximum_amount,
                cfg.draw_policy,
            )

        if asset.payout_percentage is None or asset.payout_percentage <= Decimal("0"):
            raise ValidationException(
                f"No payout configuration available for {asset.symbol}."
            )
        return (
            asset.payout_percentage,
            asset.min_trade_amount,
            asset.max_trade_amount,
            "REFUND_STAKE",
        )

    @staticmethod
    def calculate_outcome(
        *,
        direction: str,
        amount: Decimal,
        payout_percentage: Decimal,
        entry_price: Decimal,
        settlement_price: Decimal,
        draw_policy: str = "REFUND_STAKE",
    ) -> tuple[str, str, Decimal, Decimal]:
        """Return (result, terminal_status, profit_loss, total_return) using Decimal."""
        if settlement_price == entry_price:
            result = "DRAW"
            status = "DRAW"
            if draw_policy == "REFUND_STAKE":
                return result, status, Decimal("0.00000000"), amount.quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
            return result, status, Decimal("0.00000000"), Decimal("0.00000000")

        is_win = (
            (direction == "CALL" and settlement_price > entry_price)
            or (direction == "PUT" and settlement_price < entry_price)
        )
        if is_win:
            profit = (amount * payout_percentage / Decimal("100")).quantize(
                MONEY_QUANT, rounding=ROUND_HALF_UP
            )
            total_return = (amount + profit).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
            return "WIN", "WON", profit, total_return

        loss = (-amount).quantize(MONEY_QUANT, rounding=ROUND_HALF_UP)
        return "LOSS", "LOST", loss, Decimal("0.00000000")
