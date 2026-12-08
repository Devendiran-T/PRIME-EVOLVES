import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DashboardPage } from "../pages/Dashboard/DashboardPage";
import { dashboardService, type DashboardOverview } from "../services/dashboardService";
import { useAuthStore } from "../stores/useAuthStore";

const MOCK_OVERVIEW: DashboardOverview = {
  user: {
    id: 10,
    email: "devendiran@example.com",
    full_name: "Devendiran Kumar",
    phone: null,
    country: "India",
    status: "ACTIVE",
    email_verified: true,
    phone_verified: false,
    kyc_status: "PENDING_REVIEW",
    roles: ["USER"],
    last_login_at: null,
    created_at: "2026-12-08T00:00:00Z",
  },
  first_name: "Devendiran",
  balance: {
    account_id: 1,
    account_number: "DEMO-10-XY99",
    account_type: "DEMO",
    currency: "USD",
    total_balance: "10085.00",
    available_balance: "9985.00",
    reserved_balance: "100.00",
    is_virtual_funds: true,
    real_trading_enabled: false,
  },
  verification_alerts: [
    {
      code: "KYC_UNDER_REVIEW",
      title: "Verification under review",
      message: "Your KYC documents are queued for compliance review.",
      severity: "info",
      action_label: "View Status",
      action_route: "/verification",
    },
  ],
  market_overview: {
    categories: [
      { id: 1, code: "FOREX", name: "Currencies / Forex", description: null, sort_order: 1, status: "ACTIVE" },
    ],
    items: [
      {
        id: 1,
        symbol: "EUR/USD",
        display_name: "EUR/USD",
        category_code: "FOREX",
        category_name: "Currencies / Forex",
        market_type: "LIVE",
        status: "ACTIVE",
        is_tradable: true,
        payout_percentage: "85.00",
        latest_price: "1.08750",
        movement_pct: "0.24",
        provider_code: "live_forex",
        quote_timestamp: "2026-12-08T10:00:00Z",
      },
      {
        id: 2,
        symbol: "EUR/USD-OTC",
        display_name: "EUR/USD (OTC)",
        category_code: "FOREX",
        category_name: "Currencies / Forex",
        market_type: "OTC",
        status: "UNAVAILABLE",
        is_tradable: false,
        payout_percentage: null,
        latest_price: null,
        movement_pct: null,
        provider_code: "otc_feed",
        quote_timestamp: null,
      },
    ],
  },
  watchlist: [
    {
      id: 1,
      symbol: "EUR/USD",
      display_name: "EUR/USD",
      category_code: "FOREX",
      category_name: "Currencies / Forex",
      market_type: "LIVE",
      status: "ACTIVE",
      is_tradable: true,
      payout_percentage: "85.00",
      latest_price: "1.08750",
      movement_pct: "0.24",
      provider_code: "live_forex",
      quote_timestamp: "2026-12-08T10:00:00Z",
    },
  ],
  recent_trades: [
    {
      id: 55,
      public_trade_id: "TRD-55",
      asset_symbol: "EUR/USD",
      market_type: "LIVE",
      direction: "CALL",
      amount: "100.00",
      currency: "USD",
      entry_price: "1.08500",
      settlement_price: "1.08750",
      expiry_timestamp: "2026-12-08T09:59:00Z",
      status: "SETTLED",
      result: "WIN",
      profit_loss: "85.00",
      created_at: "2026-12-08T09:58:00Z",
    },
  ],
  recent_transactions: [
    {
      id: 77,
      transaction_reference: "TX-DEMO-77",
      transaction_type: "DEMO_TRADE_PROFIT",
      amount: "85.00",
      currency: "USD",
      status: "COMPLETED",
      description: "Demo trade profit +85.00 USD",
      created_at: "2026-12-08T09:59:00Z",
    },
  ],
  notifications: {
    unread_count: 1,
    items: [
      {
        id: 1,
        category: "KYC",
        title: "KYC Submission Received",
        message: "Verification reference KYC-123 is pending review.",
        tone: "gold",
        is_read: false,
        created_at: "2026-12-08T09:00:00Z",
      },
    ],
  },
  analytics: {
    period: "30d",
    total_trades: 1,
    winning_trades: 1,
    losing_trades: 0,
    draw_trades: 0,
    win_rate: "100.00",
    net_pnl: "85.00",
    currency: "USD",
    trend_points: [
      {
        label: "#1",
        cumulative_pnl: "85.00",
        trade_pnl: "85.00",
        timestamp: "2026-12-08T09:59:00Z",
      },
    ],
  },
};

function renderDashboard() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <DashboardPage />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 04 Main Dashboard", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      user: MOCK_OVERVIEW.user,
      accessToken: "token",
      isInitializing: false,
      activeAccount: null,
    });
  });

  it("renders welcome greeting, virtual balance hide/show, quick actions, LIVE/OTC separation, trades, wallet, alerts, and analytics", async () => {
    const overviewSpy = vi
      .spyOn(dashboardService, "getOverview")
      .mockResolvedValue(MOCK_OVERVIEW);
    const readSpy = vi
      .spyOn(dashboardService, "markNotificationRead")
      .mockResolvedValue();

    renderDashboard();

    expect(
      await screen.findByText(/Welcome back, Devendiran/i)
    ).toBeInTheDocument();
    expect((await screen.findAllByText(/DEMO-10-XY99/i)).length).toBeGreaterThan(0);
    expect(screen.getByText(/DEMO VIRTUAL FUNDS/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Live Account/i })).toBeDisabled();

    // Hide balance toggle
    fireEvent.click(screen.getByLabelText(/Hide balance/i));
    expect(screen.getByText(/••••••/)).toBeInTheDocument();

    // Unavailable OTC price is never fabricated
    expect(screen.getByText("Unavailable")).toBeInTheDocument();
    expect(screen.getByText(/TX-DEMO-77/i)).toBeInTheDocument();
    expect(screen.getByText(/Verification under review/i)).toBeInTheDocument();

    // Mark notification as read
    fireEvent.click(screen.getByLabelText(/Mark KYC Submission Received read/i));
    await waitFor(() => {
      expect(readSpy).toHaveBeenCalledWith(1);
    });

    // Period filter triggers overview refetch with new period
    fireEvent.click(screen.getByRole("button", { name: /^7 Days$/i }));
    await waitFor(() => {
      expect(overviewSpy).toHaveBeenCalledWith("7d");
    });
  });
});
