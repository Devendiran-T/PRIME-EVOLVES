# PRIME EVOLVES — Auth, Market Data, LIVE/OTC Separation & Trading Engine Guide

## 6. Authentication and Authorization Documentation

- **Authentication**: JWT Bearer access tokens + refresh token rotation (`auth.py`), bcrypt/passlib password hashing (`core/security.py`), email verification, password reset tokens, and login attempt lockout controls.
- **Authorization (RBAC)**:
  - Standard user isolation enforced via `get_current_user` ownership checks across wallets, trades, deposits, withdrawals, support tickets, and privacy exports.
  - Administrative operations enforced via granular RBAC (`backend/app/modules/admin/rbac.py`) with 7 roles (`SUPER_ADMIN`, `OPERATIONS_ADMIN`, `KYC_REVIEWER`, `FINANCE_REVIEWER`, `TRADING_OPERATIONS`, `SUPPORT_AGENT`, `ANALYST_READ_ONLY`) and 22 least-privilege permissions (`require_admin_permission`).

## 7. Market Data Provider Integration Guide

- Providers are configured in `market_providers` and mapped to instruments via `provider_assets` without storing raw secret credentials in the database.
- Provider health and connectivity are monitored via `/api/v1/providers` and `/api/v1/admin/dashboard/health`.
- Stale quotes exceeding `quote_stale_threshold_seconds` are rejected for quote-sensitive operations.

## 8. LIVE and OTC Data Separation Guide

- `LIVE` and `OTC` are strictly isolated by `market_type`, `provider_id`, symbol mappings, WebSocket channels, and availability checks.
- LIVE market data is never substituted for OTC data, and OTC market data is never substituted for LIVE data.
- When an OTC or LIVE provider is unavailable, the corresponding market mode reports unavailable rather than fabricating quotes or candles.

## 9. Trading Engine Documentation

- Supports all 5 asset classes: Forex / Currencies, Cryptocurrencies, Commodities, Stocks, and Indices.
- Interactive charting supports Candlestick, Line, and Area modes, multi-timeframe selection independent of trade expiry, technical indicators (SMA, EMA, WMA, Bollinger Bands, RSI, MACD, Stochastic, ATR, ADX, Parabolic SAR, Ichimoku, CCI, Williams %R, VWAP where volume is supported), and drawing tools.
- Order configuration validates trade amount limits, decimal precision, account eligibility, asset tradability, and available demo balance before creating `Trade` and `DemoOrderRequest` records.

## 10. Demo Settlement Documentation

- Trade settlement is server-authoritative (`settlement_worker` + `SettlementJob`) using backend timestamps (`expires_at`) and authoritative market quotes.
- Client-submitted prices or settlement outcomes are never accepted.
- Duplicate settlement runs are prevented via idempotency keys and atomic database transactions.
- Settled trade outcomes cannot be altered by administrators (`Admin` trades view is strictly read-only).
