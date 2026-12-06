import { createBrowserRouter } from "react-router-dom";
import { ProtectedRoute } from "../components/auth/ProtectedRoute";
import { AdminShell } from "../components/layout/AdminShell";
import { AppShell } from "../components/layout/AppShell";
import { ROUTES } from "../constants/routes";
import { AdminPage } from "../pages/Admin/AdminPage";
import { ForgotPasswordPage } from "../pages/Auth/ForgotPasswordPage";
import { LoginPage } from "../pages/Auth/LoginPage";
import { RegisterPage } from "../pages/Auth/RegisterPage";
import { ResetPasswordPage } from "../pages/Auth/ResetPasswordPage";
import { VerifyEmailPage } from "../pages/Auth/VerifyEmailPage";
import { DashboardPage } from "../pages/Dashboard/DashboardPage";
import { HistoryPage } from "../pages/History/HistoryPage";
import { LandingPage } from "../pages/Landing/LandingPage";
import { ProfilePage } from "../pages/Profile/ProfilePage";
import { SecurityPage } from "../pages/Security/SecurityPage";
import { SettingsPage } from "../pages/Settings/SettingsPage";
import { TradingTerminalPage } from "../pages/TradingTerminal/TradingTerminalPage";
import { WalletPage } from "../pages/Wallet/WalletPage";
import { WalletTransactionsPage } from "../pages/Wallet/WalletTransactionsPage";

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
      { path: ROUTES.WALLET, element: <WalletPage /> },
      { path: ROUTES.WALLET_DASHBOARD, element: <WalletPage /> },
      { path: ROUTES.WALLET_TRANSACTIONS, element: <WalletTransactionsPage /> },
      { path: ROUTES.HISTORY, element: <HistoryPage /> },
      { path: ROUTES.PROFILE, element: <ProfilePage /> },
      { path: ROUTES.SETTINGS, element: <SettingsPage /> },
      { path: ROUTES.SECURITY, element: <SecurityPage /> },
    ],
  },
  {
    path: ROUTES.TERMINAL,
    element: <TradingTerminalPage />,
  },
  {
    element: (
      <ProtectedRoute>
        <AdminShell />
      </ProtectedRoute>
    ),
    children: [{ path: ROUTES.ADMIN, element: <AdminPage /> }],
  },
]);
