"""Idempotent foundation seed script for categories, providers, sample assets, and settings."""

from datetime import time
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_session_factory
from app.models.market import (
    Asset,
    AssetCategory,
    MarketProvider,
    MarketSession,
    ProviderAsset,
)
from app.models.system import SystemSetting


def seed_foundation(db: Session) -> None:
    """Populate initial categories, providers, sample instruments, and system settings."""
    categories_data = [
        ("FOREX", "Currencies / Forex", "Major and cross foreign exchange pairs", 1),
        ("CRYPTO", "Cryptocurrencies", "Digital asset spot pairs", 2),
        ("COMMODITIES", "Commodities", "Precious metals and energy benchmarks", 3),
        ("STOCKS", "Stocks", "Global equities", 4),
        ("INDICES", "Indices", "Major equity market indices", 5),
    ]

    categories: dict[str, AssetCategory] = {}
    for code, name, desc, order in categories_data:
        existing = db.scalar(select(AssetCategory).where(AssetCategory.code == code))
        if existing is None:
            existing = AssetCategory(
                code=code, name=name, description=desc, sort_order=order, status="ACTIVE"
            )
            db.add(existing)
            db.flush()
        categories[code] = existing

    providers_data = [
        ("live_forex_primary", "Live Forex Primary Feed", "FOREX", "LIVE", 10, "API", "env:FOREX_PROVIDER_API_KEY"),
        ("otc_authorized_primary", "Authorized OTC Feed", "OTC", "OTC", 20, "OTC_FEED", "env:OTC_PROVIDER_API_KEY"),
        ("crypto_primary", "Cryptocurrency Primary Feed", "CRYPTO", "LIVE", 30, "PUBLIC_API", "adapter:coinbase_public"),
        ("commodities_primary", "Commodities Primary Feed", "COMMODITIES", "LIVE", 40, "API", "env:COMMODITIES_PROVIDER_API_KEY"),
        ("stocks_primary", "Equities Primary Feed", "STOCKS", "LIVE", 50, "API", "env:STOCKS_PROVIDER_API_KEY"),
        ("indices_primary", "Indices Primary Feed", "INDICES", "LIVE", 60, "API", "env:INDICES_PROVIDER_API_KEY"),
    ]

    providers: dict[str, MarketProvider] = {}
    for code, name, scope, market_type, priority, provider_type, config_ref in providers_data:
        existing = db.scalar(select(MarketProvider).where(MarketProvider.code == code))
        if existing is None:
            existing = MarketProvider(
                code=code,
                name=name,
                category_scope=scope,
                market_type=market_type,
                provider_type=provider_type,
                configuration_reference=config_ref,
                status="UNAVAILABLE",
                priority=priority,
                is_enabled=True,
                last_error="Awaiting authorized provider credentials",
            )
            db.add(existing)
            db.flush()
        else:
            if not existing.provider_type:
                existing.provider_type = provider_type
            if not existing.configuration_reference:
                existing.configuration_reference = config_ref
        providers[code] = existing

    # Catalog instruments across all 5 categories with strict LIVE / OTC separation.
    # OTC instruments are strictly UNAVAILABLE until an authorized OTC feed is connected.
    assets_data = [
        # LIVE Forex / Currencies
        ("EUR/USD", "EUR/USD", "FOREX", "LIVE", "EUR", "USD", "FX", "CURRENCY_PAIR", None, 5, "0.0000100000", "live_forex_primary", "EURUSD", "ACTIVE", True),
        ("GBP/USD", "GBP/USD", "FOREX", "LIVE", "GBP", "USD", "FX", "CURRENCY_PAIR", None, 5, "0.0000100000", "live_forex_primary", "GBPUSD", "ACTIVE", True),
        ("USD/JPY", "USD/JPY", "FOREX", "LIVE", "USD", "JPY", "FX", "CURRENCY_PAIR", None, 3, "0.0010000000", "live_forex_primary", "USDJPY", "ACTIVE", True),
        ("AUD/USD", "AUD/USD", "FOREX", "LIVE", "AUD", "USD", "FX", "CURRENCY_PAIR", None, 5, "0.0000100000", "live_forex_primary", "AUDUSD", "ACTIVE", True),
        ("USD/CAD", "USD/CAD", "FOREX", "LIVE", "USD", "CAD", "FX", "CURRENCY_PAIR", None, 5, "0.0000100000", "live_forex_primary", "USDCAD", "ACTIVE", True),
        ("USD/CHF", "USD/CHF", "FOREX", "LIVE", "USD", "CHF", "FX", "CURRENCY_PAIR", None, 5, "0.0000100000", "live_forex_primary", "USDCHF", "ACTIVE", True),
        ("NZD/USD", "NZD/USD", "FOREX", "LIVE", "NZD", "USD", "FX", "CURRENCY_PAIR", None, 5, "0.0000100000", "live_forex_primary", "NZDUSD", "ACTIVE", True),
        # LIVE Cryptocurrencies
        ("BTC/USD", "Bitcoin / USD", "CRYPTO", "LIVE", "BTC", "USD", "COINBASE", "CRYPTO_PAIR", "USD", 2, "0.0100000000", "crypto_primary", "BTC-USD", "ACTIVE", True),
        ("ETH/USD", "Ethereum / USD", "CRYPTO", "LIVE", "ETH", "USD", "COINBASE", "CRYPTO_PAIR", "USD", 2, "0.0100000000", "crypto_primary", "ETH-USD", "ACTIVE", True),
        ("LTC/USD", "Litecoin / USD", "CRYPTO", "LIVE", "LTC", "USD", "COINBASE", "CRYPTO_PAIR", "USD", 2, "0.0100000000", "crypto_primary", "LTC-USD", "ACTIVE", True),
        ("XRP/USD", "Ripple / USD", "CRYPTO", "LIVE", "XRP", "USD", "COINBASE", "CRYPTO_PAIR", "USD", 4, "0.0001000000", "crypto_primary", "XRP-USD", "ACTIVE", True),
        # LIVE Commodities
        ("XAU/USD", "Gold", "COMMODITIES", "LIVE", "XAU", "USD", "COMEX", "COMMODITY", "USD / oz", 2, "0.0100000000", "commodities_primary", "XAUUSD", "ACTIVE", True),
        ("XAG/USD", "Silver", "COMMODITIES", "LIVE", "XAG", "USD", "COMEX", "COMMODITY", "USD / oz", 3, "0.0010000000", "commodities_primary", "XAGUSD", "ACTIVE", True),
        ("WTI/USD", "Crude Oil", "COMMODITIES", "LIVE", "WTI", "USD", "NYMEX", "COMMODITY", "USD / bbl", 2, "0.0100000000", "commodities_primary", "USOIL", "ACTIVE", True),
        ("NG/USD", "Natural Gas", "COMMODITIES", "LIVE", "NG", "USD", "NYMEX", "COMMODITY", "USD / MMBtu", 3, "0.0010000000", "commodities_primary", "NATGAS", "ACTIVE", True),
        # LIVE Stocks
        ("AAPL", "Apple Inc.", "STOCKS", "LIVE", "AAPL", "USD", "NASDAQ", "EQUITY", "USD", 2, "0.0100000000", "stocks_primary", "AAPL", "ACTIVE", True),
        ("MSFT", "Microsoft Corp.", "STOCKS", "LIVE", "MSFT", "USD", "NASDAQ", "EQUITY", "USD", 2, "0.0100000000", "stocks_primary", "MSFT", "ACTIVE", True),
        ("NVDA", "NVIDIA Corp.", "STOCKS", "LIVE", "NVDA", "USD", "NASDAQ", "EQUITY", "USD", 2, "0.0100000000", "stocks_primary", "NVDA", "ACTIVE", True),
        ("AMZN", "Amazon.com Inc.", "STOCKS", "LIVE", "AMZN", "USD", "NASDAQ", "EQUITY", "USD", 2, "0.0100000000", "stocks_primary", "AMZN", "ACTIVE", True),
        ("TSLA", "Tesla Inc.", "STOCKS", "LIVE", "TSLA", "USD", "NASDAQ", "EQUITY", "USD", 2, "0.0100000000", "stocks_primary", "TSLA", "ACTIVE", True),
        # LIVE Indices
        ("US500", "S&P 500", "INDICES", "LIVE", "US500", "USD", "NYSE Arca", "INDEX", "pts", 2, "0.0100000000", "indices_primary", "SPX500", "ACTIVE", True),
        ("US100", "NASDAQ 100", "INDICES", "LIVE", "US100", "USD", "NASDAQ", "INDEX", "pts", 2, "0.0100000000", "indices_primary", "NAS100", "ACTIVE", True),
        ("US30", "Dow Jones", "INDICES", "LIVE", "US30", "USD", "NYSE", "INDEX", "pts", 2, "0.0100000000", "indices_primary", "DJI", "ACTIVE", True),
        ("UK100", "FTSE 100", "INDICES", "LIVE", "UK100", "GBP", "LSE", "INDEX", "pts", 2, "0.0100000000", "indices_primary", "FTSE", "ACTIVE", True),
        ("DE40", "DAX", "INDICES", "LIVE", "DE40", "EUR", "XETRA", "INDEX", "pts", 2, "0.0100000000", "indices_primary", "DAX40", "ACTIVE", True),
        # Separate OTC Catalog (strictly UNAVAILABLE until authorized OTC provider connected)
        ("EUR/USD-OTC", "EUR/USD (OTC)", "FOREX", "OTC", "EUR", "USD", "OTC", "CURRENCY_PAIR", None, 5, "0.0000100000", "otc_authorized_primary", "EURUSD_OTC", "UNAVAILABLE", False),
        ("GBP/USD-OTC", "GBP/USD (OTC)", "FOREX", "OTC", "GBP", "USD", "OTC", "CURRENCY_PAIR", None, 5, "0.0000100000", "otc_authorized_primary", "GBPUSD_OTC", "UNAVAILABLE", False),
        ("USD/JPY-OTC", "USD/JPY (OTC)", "FOREX", "OTC", "USD", "JPY", "OTC", "CURRENCY_PAIR", None, 3, "0.0010000000", "otc_authorized_primary", "USDJPY_OTC", "UNAVAILABLE", False),
        ("AUD/USD-OTC", "AUD/USD (OTC)", "FOREX", "OTC", "AUD", "USD", "OTC", "CURRENCY_PAIR", None, 5, "0.0000100000", "otc_authorized_primary", "AUDUSD_OTC", "UNAVAILABLE", False),
        ("BTC/USD-OTC", "Bitcoin / USD (OTC)", "CRYPTO", "OTC", "BTC", "USD", "OTC", "CRYPTO_PAIR", "USD", 2, "0.0100000000", "otc_authorized_primary", "BTCUSD_OTC", "UNAVAILABLE", False),
        ("XAU/USD-OTC", "Gold (OTC)", "COMMODITIES", "OTC", "XAU", "USD", "OTC", "COMMODITY", "USD / oz", 2, "0.0100000000", "otc_authorized_primary", "XAUUSD_OTC", "UNAVAILABLE", False),
        ("AAPL-OTC", "Apple Inc. (OTC)", "STOCKS", "OTC", "AAPL", "USD", "OTC", "EQUITY", "USD", 2, "0.0100000000", "otc_authorized_primary", "AAPL_OTC", "UNAVAILABLE", False),
        ("US100-OTC", "NASDAQ 100 (OTC)", "INDICES", "OTC", "US100", "USD", "OTC", "INDEX", "pts", 2, "0.0100000000", "otc_authorized_primary", "US100_OTC", "UNAVAILABLE", False),
    ]

    for (
        symbol,
        display_name,
        cat_code,
        market_type,
        base_ccy,
        quote_ccy,
        exchange,
        instrument_type,
        price_unit,
        precision,
        increment,
        provider_code,
        provider_symbol,
        status,
        is_tradable,
    ) in assets_data:
        existing = db.scalar(select(Asset).where(Asset.symbol == symbol))
        if existing is None:
            asset = Asset(
                symbol=symbol,
                display_name=display_name,
                category_id=categories[cat_code].id,
                market_type=market_type,
                base_currency=base_ccy,
                quote_currency=quote_ccy,
                exchange=exchange,
                instrument_type=instrument_type,
                price_unit=price_unit,
                price_precision=precision,
                min_price_increment=Decimal(increment),
                is_tradable=is_tradable,
                is_active=True,
                status=status,
                supported_timeframes=["1m", "2m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"],
                supported_expiry_options=[60, 120, 300, 900],
                min_trade_amount=Decimal("1.00000000"),
                max_trade_amount=Decimal("1000.00000000"),
                payout_percentage=Decimal("85.00") if is_tradable else None,
            )
            db.add(asset)
            db.flush()

            db.add(
                ProviderAsset(
                    provider_id=providers[provider_code].id,
                    asset_id=asset.id,
                    provider_symbol=provider_symbol,
                    is_primary=True,
                    status="ACTIVE" if is_tradable else "UNAVAILABLE",
                )
            )
            db.add(
                MarketSession(
                    asset_id=asset.id,
                    day_of_week=0,
                    open_time_utc=time(0, 0),
                    close_time_utc=time(23, 59),
                    is_24_7=(cat_code == "CRYPTO"),
                    status="ACTIVE",
                )
            )
        else:
            if not existing.exchange:
                existing.exchange = exchange
            if not existing.instrument_type:
                existing.instrument_type = instrument_type
            if not existing.price_unit and price_unit:
                existing.price_unit = price_unit
            if len(existing.supported_timeframes or []) < 9:
                existing.supported_timeframes = ["1m", "2m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"]

    settings_data = [
        ("real_trading_enabled", "false", "boolean", "Global switch for real-money trading", True),
        ("demo_initial_balance", "10000.00", "decimal", "Default virtual balance for demo accounts", True),
        ("platform_brand_name", "Veltrix Markets", "string", "Centralized platform display name", True),
    ]
    for key, val, val_type, desc, is_public in settings_data:
        if db.scalar(select(SystemSetting).where(SystemSetting.setting_key == key)) is None:
            db.add(
                SystemSetting(
                    setting_key=key,
                    setting_value=val,
                    value_type=val_type,
                    description=desc,
                    is_public=is_public,
                )
            )

    db.commit()


if __name__ == "__main__":
    session = get_session_factory()()
    try:
        seed_foundation(session)
        print("Foundation seed completed.")
    finally:
        session.close()
