# PRIME EVOLVES — Security, Deployment, Backup/DR & Final Release Readiness

## 15. Security Documentation

- **HTTP Security Headers** (`app/middleware/security_headers.py`): `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: strict-origin-when-cross-origin`, `Permissions-Policy`, `Cache-Control: no-store` on sensitive endpoints, and `Strict-Transport-Security` in `production`.
- **Input & Access Controls**: Pydantic schema validation, SQLAlchemy parameterized queries (SQLi-safe), IDOR ownership checks, mass-assignment protection, rate limiting (`RateLimitMiddleware`), and secret redaction (no `password_hash`, `jwt_secret`, or `kyc_encryption_key` in API responses or privacy exports).
- **Privacy Controls** (`/api/v1/users/me/privacy-export`, `/api/v1/users/me/privacy-request`): Authorized personal data export and tracked privacy request logging.

## 16. Deployment Guide

- **Backend**: Install `backend/requirements.txt`, run `alembic upgrade head`, start Uvicorn/Gunicorn (`app.main:app`) behind HTTPS reverse proxy with `APP_ENV=staging` or `production` and `DEBUG=False`.
- **Frontend**: Run `npm ci && npm run build` in `frontend/` and serve `dist/` via CDN or reverse proxy routing `/api/*` and `/ws/*` to the backend.

## 17. Environment Configuration Guide

Key environment variables (`backend/app/core/config.py`):
- `APP_ENV` (`development` | `staging` | `production`), `DEBUG` (`false`)
- `DATABASE_URL` / `MYSQL_*`, `REDIS_URL`
- `JWT_SECRET`, `KYC_ENCRYPTION_KEY`, `CORS_ORIGINS`
- `REAL_TRADING_ENABLED=false`, `PRODUCTION_DEPOSITS_ENABLED=false`, `PRODUCTION_WITHDRAWALS_ENABLED=false`, `PRODUCTION_PROMOTIONS_ENABLED=false`

## 18. Backup and Recovery Guide

- **Automated Backups**: Schedule encrypted daily snapshots + binlog/WAL archiving for ledger, trade, and audit tables (target `RPO <= 15 minutes`, `RTO <= 1 hour`).
- **Restore Verification**: Verified in automated test `test_prd18_latency_benchmark_and_backup_restore_integrity` using SQLite online backup + `PRAGMA integrity_check == ("ok",)` + row-level restore verification.
- **Migration Recovery**: Always take a verified database snapshot before running `alembic upgrade head`; keep `alembic downgrade` scripts tested for schema rollbacks.

## 19. Testing Report

- **Backend (`pytest -q`)**: Covers auth, RBAC, profile/KYC, markets, LIVE/OTC isolation, chart analysis, order config, demo trading & settlement, double-entry ledger, sandbox deposits, sandbox withdrawals, promotions/referrals, history/export, notifications/support, admin operations, and PRD 18 security/compliance/privacy/backup-restore.
- **Frontend (`npm test` + `npm run build`)**: Vitest + React Testing Library unit/integration suites and TypeScript (`tsc -b`) + Vite production bundle verification.

## 20. Final Release Readiness Report

### Compliance & Jurisdiction Release Gates (All Locked / `DISABLED`)
1. `REAL_MONEY_TRADING_APPROVED`: `DISABLED` (`is_approved=False`)
2. `LIVE_EXECUTION_PROVIDER_APPROVED`: `DISABLED` (`is_approved=False`)
3. `DEPOSIT_PRODUCTION_APPROVED`: `DISABLED` (`is_approved=False`)
4. `WITHDRAWAL_PRODUCTION_APPROVED`: `DISABLED` (`is_approved=False`)
5. `KYC_PRODUCTION_APPROVED`: `DISABLED` (`is_approved=False`)
6. `JURISDICTION_APPROVED`: `DISABLED` (`is_approved=False`, India legal review required prior to India-facing real-money launch)

Software administrators cannot unlock these gates (`PATCH /api/v1/admin/compliance/gates/{gate_code}` returns `403 Forbidden` and logs `UNAUTHORIZED_ADMIN_OVERRIDE_BLOCKED`).

### Final Project Status
**Testing Complete — Approval Pending** (Staging/Demo/Sandbox Ready; Production Real-Money Execution Locked Pending Legal, Regulatory, Broker & Payment-Provider Approvals).
