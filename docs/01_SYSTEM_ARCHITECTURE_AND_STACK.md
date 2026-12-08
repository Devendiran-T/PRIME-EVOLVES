# PRIME EVOLVES — System, Frontend, Backend, Database & API Architecture

## 1. Complete System Architecture

PRIME EVOLVES ("TRADE · INVEST · GROW") is a modular, full-stack trading, wallet, and operations platform operating in **Demo / Sandbox Mode** with locked production real-money safety gates.

- **Frontend**: React + Vite + TypeScript + Tailwind CSS (`d:\qotclone\frontend`), served via Vite on port `5173` in development with `/api` and `/ws` proxying to the backend.
- **Backend**: Python + FastAPI + SQLAlchemy 2.x + Alembic (`d:\qotclone\backend`), served via Uvicorn on port `8000`.
- **Database**: SQLite for local development/testing (`alembic upgrade head` at revision `0023_prd18_security_compliance`), MySQL 8 compatible schema for staging/production.
- **Real-Time Transport**: FastAPI WebSockets (`app/websockets/routes.py`) and background workers (`settlement_worker`, `market_stream_coordinator`).

## 2. Frontend Architecture

Located under `frontend/src/`:
- **`app/router.tsx`**: React Router v6 routes protected by `ProtectedRoute` and `AdminRoute`, wrapped in `AppShell` (user workspace) and `AdminShell` (admin operations console).
- **User Pages**: Landing (`/`), Auth (`/login`, `/register`, `/verify-email`, `/forgot-password`, `/reset-password`), Dashboard (`/dashboard`), Trading Terminal (`/terminal`), Markets (`/markets`), Watchlist (`/watchlist`), Wallet (`/wallet`, `/wallet/deposit`, `/wallet/withdraw`, `/wallet/transactions`), Bonuses & Referrals (`/bonuses`), History (`/history`), Verification & KYC (`/verification`), Profile (`/profile`), Security (`/security`), Settings & Privacy (`/settings`), Notifications (`/notifications`), Support (`/support`).
- **Admin Pages (`/admin/*`)**: `AdminPage` (14 KPI cards, safety gates banner, integration health), `AdminUsersPage` (search, suspend/reactivate), and `AdminOperationsWorkspace` (KYC review, deposits, withdrawals review, wallets/ledger/trades/promotions, trading assets & providers, notification logs, support replies/internal notes, platform settings & compliance gates, RBAC roles/assignment, audit logs & CSV export).
- **Services**: Typed Axios API clients under `frontend/src/services/` (`apiClient.ts`, `adminService.ts`, `userService.ts`, etc.).

## 3. Backend Architecture

Located under `backend/app/`:
- **`api/v1/endpoints/`**: Core endpoints for `health`, `auth`, `users`, `profile`, `kyc`, `notifications`, `dashboard`, `markets`, `market_data`, `providers`, `live_integration`, `accounts`, `trades`, `demo`, `chart_analysis`, `wallet`, `wallets`, `admin`.
- **`modules/`**: Domain-isolated feature modules for `deposits`, `withdrawals`, `promotions`, `history`, `notifications`, `support`, `admin`, and `compliance`.
- **`middleware/`**: `RequestIDMiddleware`, `RateLimitMiddleware`, `SecurityHeadersMiddleware`, and centralized exception handling (`error_handler.py`).

## 4. Database Schema Documentation

Managed via Alembic revisions `0001` through `0023_prd18_security_compliance`:
- **Identity & KYC**: `users`, `user_profiles`, `user_roles`, `user_preferences`, `email_verification_tokens`, `password_reset_tokens`, `refresh_tokens`, `kyc_submissions`, `kyc_documents`, `kyc_review_history`.
- **Markets & Providers**: `asset_categories`, `assets`, `market_providers`, `provider_assets`, `market_quotes`, `market_candles`, `market_sessions`, `provider_status_records`, `user_favorite_assets`.
- **Trading & Charts**: `accounts`, `account_settings`, `trade_contract_configs`, `trades`, `trade_events`, `trade_price_snapshots`, `demo_order_requests`, `settlement_jobs`, `user_chart_layouts`, `user_chart_drawings`, `user_indicator_settings`.
- **Wallet & Ledger**: `demo_wallets`, `demo_wallet_transactions`, `demo_ledger`, `wallet_accounts`, `ledger_journals`, `ledger_entries`, `wallet_audit_logs`.
- **Funding & Rewards (Sandbox)**: `payment_providers`, `payment_methods`, `sandbox_funding_wallets`, `deposits`, `deposit_ledger_entries`, `payout_methods`, `payout_destinations`, `withdrawals`, `withdrawal_ledger_entries`, `promotion_campaigns`, `promotional_codes`, `promotional_claims`, `promotional_rewards`, `referral_codes`, `referral_attributions`, `referral_rewards`.
- **Support, Admin & Compliance**: `support_tickets`, `support_messages` (`is_internal` flag), `support_attachments`, `support_faq_articles`, `notification_preferences`, `notification_delivery_logs`, `admin_roles`, `admin_permissions`, `admin_role_permissions`, `admin_user_roles`, `admin_audit_logs`, `operational_feature_flags`, `compliance_approval_gates`, `compliance_gate_audits`, `user_privacy_requests`.

## 5. API Documentation

Interactive OpenAPI / Swagger UI is served at `/docs`, ReDoc at `/redoc`, and schema JSON at `/openapi.json` under prefix `/api/v1`.
