import { createBrowserRouter } from "react-router-dom";
import { AdminRoute } from "../components/auth/AdminRoute";
import { ProtectedRoute } from "../components/auth/ProtectedRoute";
import { AdminShell } from "../components/layout/AdminShell";
import { AppShell } from "../components/layout/AppShell";
import { ROUTES } from "../constants/routes";
import { AdminOperationsWorkspace } from "../pages/Admin/AdminOperationsWorkspace";
import { AdminPage } from "../pages/Admin/AdminPage";
import { AdminUsersPage } from "../pages/Admin/AdminUsersPage";
import { ForgotPasswordPage } from "../pages/Auth/ForgotPasswordPage";
import { LoginPage } from "../pages/Auth/LoginPage";
import { RegisterPage } from "../pages/Auth/RegisterPage";
import { ResetPasswordPage } from "../pages/Auth/ResetPasswordPage";
import { VerifyEmailPage } from "../pages/Auth/VerifyEmailPage";
import { BonusesPage } from "../pages/Bonuses/BonusesPage";
import { DashboardPage } from "../pages/Dashboard/DashboardPage";
import { HistoryPage } from "../pages/History/HistoryPage";
import { LandingPage } from "../pages/Landing/LandingPage";
import { MarketsPage } from "../pages/Markets/MarketsPage";
import { MarketScannerPage } from "../pages/Markets/MarketScannerPage";
import { NotFoundPage } from "../pages/NotFoundPage";
import { NotificationsPage } from "../pages/Notifications/NotificationsPage";
import { ProfilePage } from "../pages/Profile/ProfilePage";
import { SecurityPage } from "../pages/Security/SecurityPage";
import { SettingsPage } from "../pages/Settings/SettingsPage";
import { SupportPage } from "../pages/Support/SupportPage";
import { TradingTerminalPage } from "../pages/TradingTerminal/TradingTerminalPage";
import { VerificationPage } from "../pages/Verification/VerificationPage";
import { DepositPage } from "../pages/Wallet/DepositPage";
import { WalletPage } from "../pages/Wallet/WalletPage";
import { WalletTransactionsPage } from "../pages/Wallet/WalletTransactionsPage";
import { WithdrawPage } from "../pages/Wallet/WithdrawPage";
import { WatchlistPage } from "../pages/Watchlist/WatchlistPage";

export const router = createBrowserRouter([
  { path: ROUTES.LANDING, element: <LandingPage /> },
  { path: ROUTES.LOGIN, element: <LoginPage /> },
  { path: ROUTES.REGISTER, element: <RegisterPage /> },
  { path: ROUTES.FORGOT_PASSWORD, element: <ForgotPasswordPage /> },
  { path: ROUTES.RESET_PASSWORD, element: <ResetPasswordPage /> },
  { path: ROUTES.VERIFY_EMAIL, element: <VerifyEmailPage /> },
  {
    element: (
      <ProtectedRoute>
        <AppShell />
      </ProtectedRoute>
    ),
    children: [
      { path: ROUTES.DASHBOARD, element: <DashboardPage /> },
      { path: "/app/dashboard", element: <DashboardPage /> },
      { path: ROUTES.MARKETS, element: <MarketsPage /> },
      { path: ROUTES.SCANNER, element: <MarketScannerPage /> },
      { path: ROUTES.WATCHLIST, element: <WatchlistPage /> },
      { path: ROUTES.HISTORY, element: <HistoryPage /> },
      { path: "/app/history", element: <HistoryPage /> },
      { path: ROUTES.WALLET, element: <WalletPage /> },
      { path: "/app/wallet", element: <WalletPage /> },
      { path: "/dashboard/wallet", element: <WalletPage /> },
      { path: ROUTES.DEPOSIT, element: <DepositPage /> },
      { path: ROUTES.WITHDRAW, element: <WithdrawPage /> },
      { path: ROUTES.TRANSACTIONS, element: <WalletTransactionsPage /> },
      { path: "/dashboard/wallet/transactions", element: <WalletTransactionsPage /> },
      { path: ROUTES.BONUSES, element: <BonusesPage /> },
      { path: ROUTES.VERIFICATION, element: <VerificationPage /> },
      { path: ROUTES.NOTIFICATIONS, element: <NotificationsPage /> },
      { path: ROUTES.SUPPORT, element: <SupportPage /> },
      { path: ROUTES.PROFILE, element: <ProfilePage /> },
      { path: "/app/profile", element: <ProfilePage /> },
      { path: ROUTES.SETTINGS, element: <SettingsPage /> },
      { path: "/app/settings", element: <SettingsPage /> },
      { path: ROUTES.SECURITY, element: <SecurityPage /> },
      { path: "/app/security", element: <SecurityPage /> },
    ],
  },
  {
    path: ROUTES.TRADE,
    element: (
      <ProtectedRoute>
        <TradingTerminalPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/terminal",
    element: (
      <ProtectedRoute>
        <TradingTerminalPage />
      </ProtectedRoute>
    ),
  },
  {
    path: "/app/terminal",
    element: (
      <ProtectedRoute>
        <TradingTerminalPage />
      </ProtectedRoute>
    ),
  },
  {
    element: (
      <ProtectedRoute>
        <AdminRoute>
          <AdminShell />
        </AdminRoute>
      </ProtectedRoute>
    ),
    children: [
      { path: ROUTES.ADMIN, element: <AdminPage /> },
      { path: ROUTES.ADMIN_USERS, element: <AdminUsersPage /> },
      {
        path: ROUTES.ADMIN_VERIFICATION,
        element: (
          <AdminOperationsWorkspace
            section="verification"
            title="KYC Verification"
            subtitle="Review submitted identity documents, verification tiers, and compliance holds."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_DEPOSITS,
        element: (
          <AdminOperationsWorkspace
            section="deposits"
            title="Deposit Management"
            subtitle="Inspect sandbox payment gateway receipts and settlement logs."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_WITHDRAWALS,
        element: (
          <AdminOperationsWorkspace
            section="withdrawals"
            title="Withdrawal Management"
            subtitle="Approve, hold, reject (releasing reserved funds), and reconcile outgoing payouts."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_TRANSACTIONS,
        element: (
          <AdminOperationsWorkspace
            section="transactions"
            title="Wallets, Ledger & Trades"
            subtitle="Inspect read-only wallet balances, double-entry ledger, demo trades, and promotions."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_TRADING,
        element: (
          <AdminOperationsWorkspace
            section="trading"
            title="Trading Configuration"
            subtitle="Configure instrument tradability and LIVE vs. OTC provider isolation."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_NOTIFICATIONS,
        element: (
          <AdminOperationsWorkspace
            section="notifications"
            title="Admin Notifications"
            subtitle="Inspect email and in-app notification delivery logs."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_SUPPORT,
        element: (
          <AdminOperationsWorkspace
            section="support"
            title="Support Tickets"
            subtitle="Triage tickets, send user-visible replies, and record internal staff notes."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_SETTINGS,
        element: (
          <AdminOperationsWorkspace
            section="settings"
            title="Platform Settings"
            subtitle="Operational feature flags and locked real-money authorization gates."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_ROLES,
        element: (
          <AdminOperationsWorkspace
            section="roles"
            title="Roles and Permissions"
            subtitle="Manage granular RBAC roles (SUPER_ADMIN, OPERATIONS_ADMIN, KYC_REVIEWER, etc.) and permissions."
          />
        ),
      },
      {
        path: ROUTES.ADMIN_AUDIT_LOGS,
        element: (
          <AdminOperationsWorkspace
            section="audit-logs"
            title="Audit Logs"
            subtitle="Immutable append-only trail of administrative actions and CSV exports."
          />
        ),
      },
    ],
  },
  { path: "*", element: <NotFoundPage /> },
]);
