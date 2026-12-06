"""Central registry separating Live Forex, OTC, Crypto, Commodities, Stocks, and Indices providers."""

from app.integrations.providers.base import BaseMarketProvider, ProviderHealth
from app.integrations.providers.disabled_otc import UnconfiguredMarketProvider


class ProviderRegistry:
    """Manages isolated provider adapter instances by category and market type."""

    def __init__(self) -> None:
        self._providers: dict[str, BaseMarketProvider] = {}
        self._register_default_placeholders()

    def _register_default_placeholders(self) -> None:
        defaults = [
            UnconfiguredMarketProvider(
                code="live_forex_primary",
                name="Live Forex Primary Feed",
                category_scope="FOREX",
                market_type="LIVE",
            ),
            UnconfiguredMarketProvider(
                code="otc_authorized_primary",
                name="Authorized OTC Feed",
                category_scope="OTC",
                market_type="OTC",
            ),
            UnconfiguredMarketProvider(
                code="crypto_primary",
                name="Cryptocurrency Primary Feed",
                category_scope="CRYPTO",
                market_type="LIVE",
            ),
            UnconfiguredMarketProvider(
                code="commodities_primary",
                name="Commodities Primary Feed",
                category_scope="COMMODITIES",
                market_type="LIVE",
            ),
            UnconfiguredMarketProvider(
                code="stocks_primary",
                name="Equities Primary Feed",
                category_scope="STOCKS",
                market_type="LIVE",
            ),
            UnconfiguredMarketProvider(
                code="indices_primary",
                name="Indices Primary Feed",
                category_scope="INDICES",
                market_type="LIVE",
            ),
        ]
        for provider in defaults:
            provider._health.status = "UNAVAILABLE"
            self._providers[provider.code] = provider

    def register(self, provider: BaseMarketProvider) -> None:
        """Register or replace a provider adapter by its unique code."""
        self._providers[provider.code] = provider

    def get(self, code: str) -> BaseMarketProvider | None:
        """Retrieve a provider adapter by code."""
        return self._providers.get(code)

    def list_statuses(self) -> list[ProviderHealth]:
        """Return runtime health status for all registered providers."""
        return [p.get_provider_status() for p in self._providers.values()]


_registry: ProviderRegistry | None = None


def get_provider_registry() -> ProviderRegistry:
    """Return singleton provider registry."""
    global _registry
    if _registry is None:
        _registry = ProviderRegistry()
    return _registry
