"""Market data quality, freshness, and quote validation monitor."""

from datetime import datetime, timezone
from decimal import Decimal, InvalidOperation

from app.core.config import get_settings
from app.integrations.market_data.base_provider import (
    DataQualityStatus,
    StandardizedQuote,
    ensure_utc,
)


class MarketDataQualityMonitor:
    """Tracks quote freshness, rejects invalid/out-of-order quotes, and detects staleness."""

    def __init__(self) -> None:
        self._last_quotes: dict[tuple[int | str, str], StandardizedQuote] = {}
        self._invalid_quote_count = 0
        self._stale_quote_count = 0

    def validate_quote(
        self,
        quote: StandardizedQuote,
        *,
        expected_market_type: str | None = None,
    ) -> StandardizedQuote | None:
        """Validate price, spread, market_type, and chronological ordering."""
        if expected_market_type and quote.market_type != expected_market_type:
            self._invalid_quote_count += 1
            return None

        try:
            if quote.price <= Decimal("0") or not quote.price.is_finite():
                self._invalid_quote_count += 1
                return None
            if quote.bid is not None and (quote.bid <= Decimal("0") or not quote.bid.is_finite()):
                self._invalid_quote_count += 1
                return None
            if quote.ask is not None and (quote.ask <= Decimal("0") or not quote.ask.is_finite()):
                self._invalid_quote_count += 1
                return None
            if quote.bid is not None and quote.ask is not None and quote.ask < quote.bid:
                self._invalid_quote_count += 1
                return None
        except (InvalidOperation, TypeError):
            self._invalid_quote_count += 1
            return None

        ts = ensure_utc(quote.timestamp)
        key = (quote.asset_id or quote.symbol, quote.market_type)
        prev = self._last_quotes.get(key)
        if prev is not None:
            prev_ts = ensure_utc(prev.timestamp)
            if ts < prev_ts:
                # Reject out-of-order quote
                return None
            if ts == prev_ts and prev.price == quote.price:
                # Reject duplicate quote
                return None

        stale = self.is_quote_stale(ts)
        normalized = quote.model_copy(
            update={
                "timestamp": ts,
                "is_stale": stale,
                "status": "STALE" if stale else quote.status,
            }
        )
        if stale:
            self._stale_quote_count += 1
        self._last_quotes[key] = normalized
        return normalized

    @staticmethod
    def is_quote_stale(timestamp: datetime, now: datetime | None = None) -> bool:
        """Return True if quote timestamp is older than configured freshness threshold."""
        threshold = get_settings().quote_stale_threshold_seconds
        ref = now or datetime.now(timezone.utc)
        age_seconds = (ensure_utc(ref) - ensure_utc(timestamp)).total_seconds()
        return age_seconds > threshold

    def evaluate_status(
        self,
        provider_status: DataQualityStatus,
        last_quote: StandardizedQuote | None,
    ) -> DataQualityStatus:
        if provider_status in {"UNAVAILABLE", "DISCONNECTED", "CONNECTING", "MARKET_CLOSED"}:
            return provider_status
        if last_quote is not None and self.is_quote_stale(last_quote.timestamp):
            return "STALE"
        return provider_status
