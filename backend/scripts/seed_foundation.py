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
        ("live_forex_primary", "Live Forex Primary Feed", "FOREX", "LIVE", 10),
        ("otc_authorized_primary", "Authorized OTC Feed", "OTC", "OTC", 20),
        ("crypto_primary", "Cryptocurrency Primary Feed", "CRYPTO", "LIVE", 30),
        ("commodities_primary", "Commodities Primary Feed", "COMMODITIES", "LIVE", 40),
        ("stocks_primary", "Equities Primary Feed", "STOCKS", "LIVE", 50),
        ("indices_primary", "Indices Primary Feed", "INDICES", "LIVE", 60),
    ]

    providers: dict[str, MarketProvider] = {}
    for code, name, scope, market_type, priority in providers_data:
        existing = db.scalar(select(MarketProvider).where(MarketProvider.code == code))
        if existing is None:
            existing = MarketProvider(
                code=code,
                name=name,
                category_scope=scope,
                market_type=market_type,
                status="UNAVAILABLE",
                priority=priority,
                is_enabled=True,
                last_error="Awaiting authorized provider credentials",
            )
            db.add(existing)
            db.flush()
        providers[code] = existing

    # Sample catalog instruments across all 5 categories + LIVE/OTC separation.
    # OTC instruments are explicitly UNAVAILABLE until an authorized OTC feed is connected.
    assets_data = [
        ("EUR/USD", "EUR/USD", "FOREX", "LIVE", "EUR", "USD", 5, "0.0000100000", "live_forex_primary", "EURUSD", "ACTIVE", True),
        ("GBP/USD", "GBP/USD", "FOREX", "LIVE", "GBP", "USD", 5, "0.0000100000", "live_forex_primary", "GBPUSD", "ACTIVE", True),
        ("EUR/USD-OTC", "EUR/USD (OTC)", "FOREX", "OTC", "EUR", "USD", 5, "0.0000100000", "otc_authorized_primary", "EURUSD_OTC", "UNAVAILABLE", False),
        ("BTC/USD", "Bitcoin / USD", "CRYPTO", "LIVE", "BTC", "USD", 2, "0.0100000000", "crypto_primary", "BTC-USD", "ACTIVE", True),
        ("ETH/USD", "Ethereum / USD", "CRYPTO", "LIVE", "ETH", "USD", 2, "0.0100000000", "crypto_primary", "ETH-USD", "ACTIVE", True),
        ("XAU/USD", "Gold", "COMMODITIES", "LIVE", "XAU", "USD", 2, "0.0100000000", "commodities_primary", "XAUUSD", "ACTIVE", True),
        ("WTI/USD", "Crude Oil", "COMMODITIES", "LIVE", "WTI", "USD", 2, "0.0100000000", "commodities_primary", "USOIL", "ACTIVE", True),
        ("AAPL", "Apple Inc.", "STOCKS", "LIVE", "AAPL", "USD", 2, "0.0100000000", "stocks_primary", "AAPL", "ACTIVE", True),
        ("NVDA", "NVIDIA Corp.", "STOCKS", "LIVE", "NVDA", "USD", 2, "0.0100000000", "stocks_primary", "NVDA", "ACTIVE", True),
        ("US500", "US 500", "INDICES", "LIVE", "US500", "USD", 2, "0.0100000000", "indices_primary", "SPX500", "ACTIVE", True),
        ("US100", "US Tech 100", "INDICES", "LIVE", "US100", "USD", 2, "0.0100000000", "indices_primary", "NAS100", "ACTIVE", True),
    ]

    for (
        symbol,
        display_name,
        cat_code,
        market_type,
        base_ccy,
        quote_ccy,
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
                price_precision=precision,
                min_price_increment=Decimal(increment),
                is_tradable=is_tradable,
                is_active=True,
                status=status,
                supported_timeframes=["1m", "2m", "5m", "15m", "1h"],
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
