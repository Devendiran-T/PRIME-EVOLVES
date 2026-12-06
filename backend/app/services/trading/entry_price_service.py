"""Validated entry price capture service."""

from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from app.core.exceptions import ProviderUnavailableException, ValidationException
from app.models.market import Asset
from app.services.market_data.market_data_service import MarketDataService


class EntryPriceService:
    """Obtains and validates eligible entry quotes from the market data service."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.market_data = MarketDataService(db)

    async def capture_entry_price(
        self, asset: Asset
    ) -> tuple[Decimal, datetime, datetime]:
        """Return (entry_price, provider_timestamp, received_at) or raise on stale/unavailable."""
        status_info = self.market_data.get_asset_status(asset.id)
        if status_info.session_status == "CLOSED":
            raise ValidationException(f"Market is closed for {asset.symbol}.")

        quote = await self.market_data.get_latest_quote(
            asset.id, market_type=asset.market_type
        )
        if quote.price is None or quote.timestamp is None:
            raise ProviderUnavailableException(
                quote.message or f"No live entry quote available for {asset.symbol}."
            )
        if quote.is_stale or quote.status in {"STALE", "DISCONNECTED", "UNAVAILABLE"}:
            raise ValidationException(
                f"Cannot open trade on {asset.symbol}: quote is {quote.status.lower()}."
            )

        return quote.price, quote.timestamp, datetime.now(timezone.utc)
