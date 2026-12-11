"""Timeframe mapping between PRIME EVOLVES chart timeframes and PyQuotex candle periods."""

from app.core.exceptions import ValidationException

# PyQuotex Quotex.size = [5, 10, 15, 30, 60, 120, 300, 600, 900, 1800, 3600, 7200, 14400, 86400]
QUOTEX_TIMEFRAME_SECONDS: dict[str, int] = {
    "5s": 5,
    "10s": 10,
    "15s": 15,
    "30s": 30,
    "1m": 60,
    "2m": 120,
    "5m": 300,
    "10m": 600,
    "15m": 900,
    "30m": 1800,
    "1h": 3600,
    "2h": 7200,
    "4h": 14400,
    "1d": 86400,
}

# Supported on both PRIME EVOLVES TIMEFRAME_CATALOG and PyQuotex
SUPPORTED_PLATFORM_TIMEFRAMES: list[str] = [
    "5s",
    "10s",
    "15s",
    "30s",
    "1m",
    "2m",
    "3m",
    "5m",
    "10m",
    "15m",
    "30m",
    "1h",
    "4h",
    "1d",
]


def map_timeframe_to_seconds(timeframe: str) -> int:
    """Convert a platform timeframe string (e.g. '1m') to PyQuotex period seconds."""
    key = timeframe.strip().lower()
    if key not in QUOTEX_TIMEFRAME_SECONDS:
        raise ValidationException(
            f"Timeframe '{timeframe}' is not supported by PyQuotex. "
            f"Supported: {', '.join(SUPPORTED_PLATFORM_TIMEFRAMES)}."
        )
    return QUOTEX_TIMEFRAME_SECONDS[key]
