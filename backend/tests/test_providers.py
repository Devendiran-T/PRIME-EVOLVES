"""Provider endpoints and adapter reliability tests."""

from datetime import datetime, timezone
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.core.exceptions import ProviderUnavailableException
from app.integrations.providers.base import QuoteData
from app.integrations.providers.disabled_otc import UnconfiguredMarketProvider


def test_list_providers_and_statuses(client: TestClient) -> None:
    providers_resp = client.get("/api/v1/providers")
    assert providers_resp.status_code == 200
    codes = {p["code"] for p in providers_resp.json()}
    assert {"live_forex_primary", "otc_authorized_primary", "crypto_primary"}.issubset(codes)

    status_resp = client.get("/api/v1/providers/status")
    assert status_resp.status_code == 200
    assert len(status_resp.json()) >= 6


@pytest.mark.asyncio
async def test_unconfigured_otc_provider_never_fabricates_prices() -> None:
    provider = UnconfiguredMarketProvider(
        code="otc_test",
        name="OTC Test",
        category_scope="OTC",
        market_type="OTC",
    )
    assert await provider.connect() is False
    assert await provider.get_current_quote("EUR/USD-OTC") is None
    assert await provider.get_historical_candles("EUR/USD-OTC", "1m") == []
    with pytest.raises(ProviderUnavailableException):
        await provider.subscribe_price_updates(["EUR/USD-OTC"], lambda _q: None)  # type: ignore[arg-type,return-value]


def test_quote_validation_rejects_invalid_and_duplicate_quotes() -> None:
    provider = UnconfiguredMarketProvider(
        code="forex_test",
        name="Forex Test",
        category_scope="FOREX",
        market_type="LIVE",
    )
    now = datetime.now(timezone.utc)

    # Reject non-positive
    bad_quote = QuoteData("EUR/USD", "LIVE", Decimal("0"), Decimal("1.1"), now, "forex_test")
    assert provider.validate_and_deduplicate_quote(bad_quote) is None

    # Reject inverted spread
    inverted = QuoteData("EUR/USD", "LIVE", Decimal("1.12"), Decimal("1.10"), now, "forex_test")
    assert provider.validate_and_deduplicate_quote(inverted) is None

    # Accept valid quote
    valid = QuoteData("EUR/USD", "LIVE", Decimal("1.1000"), Decimal("1.1002"), now, "forex_test")
    assert provider.validate_and_deduplicate_quote(valid) == valid

    # Reject duplicate quote
    assert provider.validate_and_deduplicate_quote(valid) is None
