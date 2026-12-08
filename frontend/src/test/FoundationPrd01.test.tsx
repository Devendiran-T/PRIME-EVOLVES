import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AdminRoute } from "../components/auth/AdminRoute";
import { ConfirmationDialog } from "../components/common/ConfirmationDialog";
import { AdminShell } from "../components/layout/AdminShell";
import { AppShell } from "../components/layout/AppShell";
import { ProfileDropdown } from "../components/navigation/ProfileDropdown";
import { BonusesPage } from "../pages/Bonuses/BonusesPage";
import { HistoryPage } from "../pages/History/HistoryPage";
import { MarketsPage } from "../pages/Markets/MarketsPage";
import { NotificationsPage } from "../pages/Notifications/NotificationsPage";
import { SupportPage } from "../pages/Support/SupportPage";
import { VerificationPage } from "../pages/Verification/VerificationPage";
import { DepositPage } from "../pages/Wallet/DepositPage";
import { WithdrawPage } from "../pages/Wallet/WithdrawPage";
import { WatchlistPage } from "../pages/Watchlist/WatchlistPage";
import { useAppStore } from "../stores/useAppStore";
import { useAuthStore } from "../stores/useAuthStore";

vi.mock("../services/healthService", () => ({
  healthService: {
    getSystemHealth: vi.fn().mockResolvedValue({
      status: "healthy",
      service: "PRIME EVOLVES",
      environment: "test",
      timestamp: "2026-12-08T00:00:00Z",
      real_trading_enabled: false,
      components: [],
    }),
  },
}));

vi.mock("../services/marketService", () => ({
  marketService: {
    listCategories: vi.fn().mockResolvedValue([]),
    listAssets: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 24, total_pages: 1 }),
    searchAssets: vi.fn().mockResolvedValue({ items: [], total: 0, page: 1, page_size: 24, total_pages: 1 }),
    getMarketFeedStatus: vi.fn().mockResolvedValue({
      live_available: false,
      otc_available: false,
      live_providers_total: 5,
      live_providers_connected: 0,
      otc_providers_total: 1,
      otc_providers_connected: 0,
      message: "Awaiting provider configuration",
      last_updated_at: null,
      providers: [],
    }),
    getAssetDetail: vi.fn().mockResolvedValue(null),
    listFavorites: vi.fn().mockResolvedValue([]),
    listFavoriteDetails: vi.fn().mockResolvedValue([]),
  },
}));

vi.mock("../services/tradeService", () => ({
  tradeService: {
    listOpenTrades: vi.fn().mockResolvedValue({ items: [], total: 0 }),
    listTradeHistory: vi.fn().mockResolvedValue({ items: [], total: 0 }),
  },
}));

vi.mock("../services/walletService", () => ({
  walletService: {
    getSummary: vi.fn().mockResolvedValue({
      wallet: {
        id: 1,
        user_id: 1,
        account_id: 1,
        account_number: "DEMO-1-ABCD",
        account_type: "DEMO",
        currency: "USD",
        initial_balance: "10000.00",
        current_balance: "10000.00",
        available_balance: "10000.00",
        reserved_balance: "0.00",
        total_profit: "0.00",
        total_loss: "0.00",
        net_pnl: "0.00",
        status: "ACTIVE",
        real_funding_enabled: false,
        created_at: "2026-12-08T00:00:00Z",
        updated_at: "2026-12-08T00:00:00Z",
      },
      total_credits: "10000.00",
      total_debits: "0.00",
      total_reserved: "0.00",
      total_released: "0.00",
      total_profit: "0.00",
      total_loss: "0.00",
      net_pnl: "0.00",
      open_trades_count: 0,
      reset_count: 0,
      can_reset: true,
      reset_block_reason: null,
      reconciled: true,
      reconciliation_delta: "0.00",
    }),
    listTransactions: vi.fn().mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 10,
      total_pages: 1,
    }),
    getAnalytics: vi.fn().mockResolvedValue({
      range: "30d",
      currency: "USD",
      current_balance: "10000.00",
      available_balance: "10000.00",
      reserved_balance: "0.00",
      total_credits: "10000.00",
      total_reserved_volume: "0.00",
      total_profits: "0.00",
      total_losses: "0.00",
      net_pnl: "0.00",
      transaction_count: 0,
      history: [],
    }),
  },
}));

function renderWithProviders(ui: React.ReactElement, initialEntries = ["/"]) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 01 Platform Foundation & UI/UX", () => {
  beforeEach(() => {
    useAppStore.setState({ sidebarOpen: false, sidebarCollapsed: false });
    useAuthStore.setState({
      accessToken: "token",
      isInitializing: false,
      user: {
        id: 1,
        email: "trader@example.com",
        full_name: "Alex Morgan",
        phone: null,
        country: "United Kingdom",
        status: "ACTIVE",
        email_verified: true,
        roles: ["USER"],
        last_login_at: null,
        created_at: "2026-12-08T00:00:00Z",
      },
      activeAccount: {
        id: 1,
        user_id: 1,
        account_number: "DEMO-1-ABCD",
        account_type: "DEMO",
        currency: "USD",
        balance: "10000.00",
        status: "ACTIVE",
        is_active: true,
        is_default: true,
        real_trading_enabled: false,
        created_at: "2026-12-08T00:00:00Z",
      },
    });
  });

  it("renders AppShell with all 13 navigation items and toggles sidebar collapse", () => {
    renderWithProviders(
      <Routes>
        <Route element={<AppShell />}>
          <Route path="/dashboard" element={<div>Dashboard Content</div>} />
        </Route>
      </Routes>,
      ["/dashboard"]
    );

    const expectedLabels = [
      "Dashboard",
      "Trade",
      "Markets",
      "Watchlist",
      "Trading History",
      "Wallet",
      "Deposit",
      "Withdraw",
      "Transactions",
      "Bonuses",
      "Verification",
      "Support",
      "Settings",
    ];
    for (const label of expectedLabels) {
      expect(screen.getAllByText(label).length).toBeGreaterThan(0);
    }

    const collapseBtn = screen.getByLabelText(/Collapse sidebar/i);
    fireEvent.click(collapseBtn);
    expect(useAppStore.getState().sidebarCollapsed).toBe(true);
  });

  it("opens and closes ProfileDropdown", () => {
    renderWithProviders(<ProfileDropdown />);
    fireEvent.click(screen.getByLabelText(/User profile menu/i));
    expect(screen.getByRole("menu")).toBeInTheDocument();
    expect(screen.getByText(/KYC Verification/i)).toBeInTheDocument();

    fireEvent.keyDown(window, { key: "Escape" });
    expect(screen.queryByRole("menu")).not.toBeInTheDocument();
  });

  it("handles ConfirmationDialog modal interactions", () => {
    const onConfirm = vi.fn();
    const onCancel = vi.fn();
    render(
      <ConfirmationDialog
        open
        title="Confirm Action"
        description="Proceed with foundation check?"
        onConfirm={onConfirm}
        onCancel={onCancel}
      />
    );

    expect(screen.getByRole("dialog", { name: /Confirm Action/i })).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /^Confirm$/i }));
    expect(onConfirm).toHaveBeenCalledTimes(1);
    fireEvent.click(screen.getByRole("button", { name: /^Cancel$/i }));
    expect(onCancel).toHaveBeenCalledTimes(1);
  });

  it("enforces AdminRoute role check and renders AdminShell navigation", () => {
    renderWithProviders(
      <AdminRoute>
        <div>Secret Admin</div>
      </AdminRoute>
    );
    expect(screen.getByText(/Administrative Access Required/i)).toBeInTheDocument();

    cleanup();
    useAuthStore.setState({
      user: {
        ...useAuthStore.getState().user!,
        roles: ["ADMIN"],
      },
    });
    renderWithProviders(
      <Routes>
        <Route
          element={
            <AdminRoute>
              <AdminShell />
            </AdminRoute>
          }
        >
          <Route path="/admin" element={<div>Admin Overview Body</div>} />
        </Route>
      </Routes>,
      ["/admin"]
    );
    expect(screen.getByText(/Admin Overview Body/i)).toBeInTheDocument();
    expect(screen.getByText(/User Management/i)).toBeInTheDocument();
    expect(screen.getByText(/Audit Logs/i)).toBeInTheDocument();
  });

  it("renders foundation pages with safe disabled/empty states and zero fake data", async () => {
    renderWithProviders(
      <>
        <MarketsPage />
        <WatchlistPage />
        <DepositPage />
        <WithdrawPage />
        <VerificationPage />
        <BonusesPage />
        <NotificationsPage />
        <SupportPage />
        <HistoryPage />
      </>
    );

    expect(await screen.findByText(/Asset Explorer/i)).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Deposit Disabled \(Demo Mode Active\)/i })
    ).toBeDisabled();
    expect(
      screen.getByRole("button", { name: /Withdrawal Disabled \(Demo Mode Active\)/i })
    ).toBeDisabled();
    expect(screen.getByText(/KYC & Identity Verification/i)).toBeInTheDocument();
    expect(screen.getByText(/Bonuses & Promotions/i)).toBeInTheDocument();
    expect(screen.getByText(/Customer Support & Help Centre/i)).toBeInTheDocument();
    expect(screen.getByText(/Trading History/i)).toBeInTheDocument();
  });
});
