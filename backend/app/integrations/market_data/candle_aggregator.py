"""OHLCV candle validation and mathematically valid timeframe aggregation."""

from datetime import datetime, timedelta
from decimal import Decimal

from app.integrations.market_data.base_provider import StandardizedCandle, ensure_utc

TIMEFRAME_SECONDS: dict[str, int] = {
    "5s": 5,
    "10s": 10,
    "15s": 15,
    "30s": 30,
    "1m": 60,
    "2m": 120,
    "3m": 180,
    "5m": 300,
    "10m": 600,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "4h": 14400,
    "1d": 86400,
    "1w": 604800,
}

TIMEFRAME_CATALOG: list[dict[str, object]] = [
    {"id": "5s", "label": "5s", "seconds": 5, "requires_subminute_feed": True},
    {"id": "10s", "label": "10s", "seconds": 10, "requires_subminute_feed": True},
    {"id": "15s", "label": "15s", "seconds": 15, "requires_subminute_feed": True},
    {"id": "30s", "label": "30s", "seconds": 30, "requires_subminute_feed": True},
    {"id": "1m", "label": "1m", "seconds": 60, "requires_subminute_feed": False},
    {"id": "2m", "label": "2m", "seconds": 120, "requires_subminute_feed": False},
    {"id": "3m", "label": "3m", "seconds": 180, "requires_subminute_feed": False},
    {"id": "5m", "label": "5m", "seconds": 300, "requires_subminute_feed": False},
    {"id": "10m", "label": "10m", "seconds": 600, "requires_subminute_feed": False},
    {"id": "15m", "label": "15m", "seconds": 900, "requires_subminute_feed": False},
    {"id": "30m", "label": "30m", "seconds": 1800, "requires_subminute_feed": False},
    {"id": "1h", "label": "1h", "seconds": 3600, "requires_subminute_feed": False},
    {"id": "4h", "label": "4h", "seconds": 14400, "requires_subminute_feed": False},
    {"id": "1d", "label": "1d", "seconds": 86400, "requires_subminute_feed": False},
    {"id": "1w", "label": "1w", "seconds": 604800, "requires_subminute_feed": False},
]


def validate_candle(candle: StandardizedCandle) -> bool:
    """Verify OHLC invariants and positive finite prices."""
    if candle.open <= Decimal("0") or candle.close <= Decimal("0"):
        return False
    if candle.high < candle.low:
        return False
    if candle.high < max(candle.open, candle.close):
        return False
    if candle.low > min(candle.open, candle.close):
        return False
    if candle.volume is not None and candle.volume < Decimal("0"):
        return False
    return True


def filter_and_sort_candles(
    candles: list[StandardizedCandle],
) -> list[StandardizedCandle]:
    """Reject invalid candles and sort chronologically without fabricating gaps."""
    valid = [c for c in candles if validate_candle(c)]
    valid.sort(key=lambda c: ensure_utc(c.time))
    deduped: list[StandardizedCandle] = []
    seen_times: set[datetime] = set()
    for c in valid:
        ts = ensure_utc(c.time)
        if ts not in seen_times:
            seen_times.add(ts)
            deduped.append(c)
    return deduped


def aggregate_candles(
    source_candles: list[StandardizedCandle],
    target_timeframe: str,
) -> list[StandardizedCandle]:
    """Aggregate lower-timeframe candles (e.g. 1m -> 2m, 5m) safely.

    Never mixes different market types or providers, and never fabricates missing buckets.
    """
    if target_timeframe not in TIMEFRAME_SECONDS:
        return []
    bucket_sec = TIMEFRAME_SECONDS[target_timeframe]
    ordered = filter_and_sort_candles(source_candles)
    if not ordered:
        return []

    first_provider = ordered[0].provider
    first_market_type = ordered[0].market_type
    first_asset_id = ordered[0].asset_id

    buckets: dict[datetime, list[StandardizedCandle]] = {}
    for c in ordered:
        if c.provider != first_provider or c.market_type != first_market_type:
            raise ValueError("Cannot aggregate candles across different providers or market types.")
        ts = ensure_utc(c.time)
        epoch = int(ts.timestamp())
        bucket_epoch = (epoch // bucket_sec) * bucket_sec
        bucket_dt = datetime.fromtimestamp(bucket_epoch, tz=ts.tzinfo)
        buckets.setdefault(bucket_dt, []).append(c)

    result: list[StandardizedCandle] = []
    for bucket_dt in sorted(buckets.keys()):
        group = buckets[bucket_dt]
        vol_values = [g.volume for g in group if g.volume is not None]
        agg_volume = sum(vol_values, Decimal("0")) if len(vol_values) == len(group) else None
        result.append(
            StandardizedCandle(
                asset_id=first_asset_id,
                market_type=first_market_type,
                timeframe=target_timeframe,
                time=bucket_dt,
                open=group[0].open,
                high=max(g.high for g in group),
                low=min(g.low for g in group),
                close=group[-1].close,
                volume=agg_volume,
                provider=first_provider,
            )
        )
    return result
