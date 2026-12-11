"""Market data provider registry enforcing strict LIVE/OTC separation."""

from app.core.config import get_settings
from app.integrations.market_data.base_provider import (
    BaseMarketDataProvider,
    MarketType,
    ProviderAssetSpec,
    ProviderStatusSnapshot,
)
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.integrations.market_data.forex.adapter import ApiKeyGatedLiveProvider
from app.integrations.market_data.otc.adapter import AuthorizedOTCProvider
from app.integrations.quotex.market_data_adapter import QuotexMarketDataProvider


class MarketDataProviderRegistry:
    """Manages category-specific LIVE and OTC adapters without cross-market fallback."""

    def __init__(self) -> None:
        self._providers: dict[str, BaseMarketDataProvider] = {}
        self._register_configured_providers()

    def _register_configured_providers(self) -> None:
        settings = get_settings()

        self.register(
            ApiKeyGatedLiveProvider(
                code="live_forex_primary",
                name="Live Forex Primary Feed",
                category_scope="FOREX",
                api_key=settings.forex_provider_api_key,
                provider_name=settings.live_forex_provider,
                default_specs=[
                    ProviderAssetSpec(
                        provider_symbol="EUR/USD",
                        symbol="EUR/USD",
                        display_name="EUR/USD",
                        category_code="FOREX",
                        market_type="LIVE",
                        base_currency="EUR",
                        quote_currency="USD",
                        price_precision=5,
                    )
                ],
            )
        )
        self.register(CoinbasePublicCryptoProvider())
        self.register(
            ApiKeyGatedLiveProvider(
                code="commodities_primary",
                name="Commodities Primary Feed",
                category_scope="COMMODITIES",
                api_key=settings.commodities_provider_api_key,
                provider_name=settings.live_commodities_provider,
                default_specs=[],
            )
        )
        self.register(
            ApiKeyGatedLiveProvider(
                code="stocks_primary",
                name="Equities Primary Feed",
                category_scope="STOCKS",
                api_key=settings.stocks_provider_api_key,
                provider_name=settings.live_stocks_provider,
                default_specs=[],
            )
        )
        self.register(
            ApiKeyGatedLiveProvider(
                code="indices_primary",
                name="Indices Primary Feed",
                category_scope="INDICES",
                api_key=settings.indices_provider_api_key,
                provider_name=settings.live_indices_provider,
                default_specs=[],
            )
        )
        self.register(
            AuthorizedOTCProvider(
                api_key=settings.otc_provider_api_key,
                provider_name=settings.otc_provider,
            )
        )
        self.register(
            QuotexMarketDataProvider(
                code="quotex_live",
                name="Quotex Live Feed",
                category_scope="MULTI",
                market_type="LIVE",
            )
        )
        self.register(
            QuotexMarketDataProvider(
                code="quotex_otc",
                name="Quotex Authorized OTC Feed",
                category_scope="OTC",
                market_type="OTC",
            )
        )

    def register(self, provider: BaseMarketDataProvider) -> None:
        self._providers[provider.code] = provider

    def get(
        self, code: str, *, required_market_type: MarketType | None = None
    ) -> BaseMarketDataProvider | None:
        provider = self._providers.get(code)
        if provider is None:
            return None
        if required_market_type and provider.market_type != required_market_type:
            # Never cross LIVE and OTC market types
            return None
        return provider

    def list_statuses(self) -> list[ProviderStatusSnapshot]:
        return [p.get_provider_status() for p in self._providers.values()]


_market_registry: MarketDataProviderRegistry | None = None


def get_market_data_registry() -> MarketDataProviderRegistry:
    global _market_registry
    if _market_registry is None:
        _market_registry = MarketDataProviderRegistry()
    return _market_registry
