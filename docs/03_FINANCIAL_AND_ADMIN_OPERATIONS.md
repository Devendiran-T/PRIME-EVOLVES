# PRIME EVOLVES — Wallet, Deposits, Withdrawals & Admin Operations Manual

## 11. Wallet and Ledger Documentation

- **Decimal Precision**: All monetary values use `Decimal` / SQL `Numeric(18, 2)` — never binary floating point.
- **Double-Entry Ledger**: `WalletAccount`, `LedgerJournal`, `LedgerEntry`, and `WalletAuditLog` record balanced debits and credits with idempotency references.
- **Account Separation**: Demo trading balances (`DemoWallet`), sandbox funding wallets (`SandboxFundingWallet`), and promotional bonus balances remain isolated. Direct balance overwrites are prohibited in both user and admin interfaces.

## 12. Deposit Integration Documentation

- Operates strictly in **Sandbox / Test Mode** (`production_deposits_enabled = False`).
- Deposit workflow: Initiate deposit session (`/api/v1/deposits/create`) -> Sandbox payment completion or signed webhook event verification (`/api/v1/payments/sandbox/complete`) -> Idempotent ledger credit -> Status history tracking.
- Browser redirects alone are never treated as authoritative payment confirmation.

## 13. Withdrawal Integration Documentation

- Operates strictly in **Sandbox / Simulation Mode** (`production_withdrawals_enabled = False`).
- Payout destinations (`PayoutDestination`) encrypt sensitive account payloads and display masked values (`****4242`).
- Withdrawal lifecycle: Verify destination ownership -> Reserve funds atomically -> Review (`APPROVE`, `HOLD`, or `REJECT`) -> On `REJECT`, `release_reserved_withdrawal` atomically restores reserved funds back to available balance.

## 14. Admin Operations Manual

Accessible at `/admin` for authorized staff roles:
- **Overview**: 14 KPI telemetry cards, locked real-money safety gates banner, and Integration & Provider Health.
- **Users & KYC**: Search accounts, suspend/reactivate with mandatory audit reason, and review KYC submissions (`APPROVED`, `RESUBMISSION_REQUIRED`, `REJECTED`).
- **Finance & Trading Ops**: Review sandbox withdrawals, inspect read-only wallets/ledger/trades, toggle promotion campaigns, pause/enable asset tradability, and monitor isolated `LIVE`/`OTC` providers.
- **Support**: Assign tickets, send user-visible replies, and record internal staff notes (`is_internal=True`, strictly excluded from end-user ticket views).
- **Governance**: Manage RBAC role assignments, operational feature flags, inspect immutable `AdminAuditLog`, and export CSV reports (`/api/v1/admin/reports/export`).
