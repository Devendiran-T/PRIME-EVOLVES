"""PyQuotex broker adapter package for PRIME EVOLVES."""

from app.integrations.quotex.client_manager import (
    QuotexConnectionManager,
    get_quotex_connection_manager,
)
from app.integrations.quotex.execution_adapter import QuotexExecutionAdapter
from app.integrations.quotex.market_data_adapter import QuotexMarketDataProvider
from app.integrations.quotex.timeframe_mapper import (
    QUOTEX_TIMEFRAME_SECONDS,
    SUPPORTED_PLATFORM_TIMEFRAMES,
    map_timeframe_to_seconds,
)

__all__ = [
    "QUOTEX_TIMEFRAME_SECONDS",
    "SUPPORTED_PLATFORM_TIMEFRAMES",
    "QuotexConnectionManager",
    "QuotexExecutionAdapter",
    "QuotexMarketDataProvider",
    "get_quotex_connection_manager",
    "map_timeframe_to_seconds",
]
