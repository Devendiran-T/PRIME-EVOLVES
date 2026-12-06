"""Symbol normalization and strict LIVE/OTC provider mapping."""

from app.integrations.market_data.base_provider import MarketType


def normalize_symbol(raw_symbol: str) -> str:
    """Normalize instrument symbol to canonical uppercase format."""
    return raw_symbol.strip().upper().replace(" ", "")


class SymbolMapper:
    """Maps internal (asset_id, market_type) to provider symbols without cross-market leakage."""

    def __init__(self) -> None:
        self._forward: dict[tuple[int, MarketType, str], str] = {}
        self._reverse: dict[tuple[str, str, MarketType], int] = {}

    def register(
        self,
        *,
        asset_id: int,
        market_type: MarketType,
        provider_code: str,
        provider_symbol: str,
    ) -> None:
        self._forward[(asset_id, market_type, provider_code)] = provider_symbol
        self._reverse[(provider_code, provider_symbol, market_type)] = asset_id

    def get_provider_symbol(
        self, asset_id: int, market_type: MarketType, provider_code: str
    ) -> str | None:
        return self._forward.get((asset_id, market_type, provider_code))

    def get_asset_id(
        self, provider_code: str, provider_symbol: str, market_type: MarketType
    ) -> int | None:
        return self._reverse.get((provider_code, provider_symbol, market_type))
