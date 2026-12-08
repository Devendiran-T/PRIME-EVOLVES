import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TerminalLayout } from "../features/terminal/components/TerminalLayout";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import { calculatePotentialPayout } from "../features/terminal/utils/payout";
import { marketService } from "../services/marketService";
import { tradeService } from "../services/tradeService";
import { useAuthStore } from "../stores/useAuthStore";
import type { Asset } from "../types/market";

const MOCK_ASSETS: Asset[] = [
  {
    id: 1,
    symbol: "EUR/USD",
    display_name: "EUR/USD",
    category_id: 1,
    category_code: "FOREX",
    category_name: "Currencies / Forex",
    market_type: "LIVE",
    base_currency: "EUR",
    quote_currency: "USD",
    price_precision: 5,
    min_price_increment: "0.0000100000",
    is_tradable: true,
    is_active: true,
    status: "ACTIVE",
    supported_timeframes: ["1m", "2m", "5m"],
    supported_expiry_options: [60, 120, 300],
    min_trade_amount: "1.00000000",
    max_trade_amount: "1000.00000000",
    payout_percentage: "85.00",
    last_data_update_at: null,
    primary_provider_code: "live_forex_primary",
  },
  {
    id: 2,
    symbol: "EUR/USD-OTC",
    display_name: "EUR/USD (OTC)",
    category_id: 1,
    category_code: "FOREX",
    category_name: "Currencies / Forex",
    market_type: "OTC",
    base_currency: "EUR",
    quote_currency: "USD",
    price_precision: 5,
    min_price_increment: "0.0000100000",
    is_tradable: false,
    is_active: true,
    status: "UNAVAILABLE",
    supported_timeframes: ["1m", "2m", "5m"],
    supported_expiry_options: [60, 120, 300],
    min_trade_amount: "1.00000000",
    max_trade_amount: "1000.00000000",
    payout_percentage: null,
    last_data_update_at: null,
    primary_provider_code: "otc_authorized_primary",
  },
  {
    id: 3,
    symbol: "BTC/USD",
    display_name: "Bitcoin / USD",
    category_id: 2,
    category_code: "CRYPTO",
    category_name: "Cryptocurrencies",
    market_type: "LIVE",
    base_currency: "BTC",
    quote_currency: "USD",
    price_precision: 2,
    min_price_increment: "0.0100000000",
    is_tradable: true,
    is_active: true,
    status: "ACTIVE",
    supported_timeframes: ["1m", "5m"],
    supported_expiry_options: [60, 300],
    min_trade_amount: "1.00000000",
    max_trade_amount: "1000.00000000",
    payout_percentage: "85.00",
    last_data_update_at: null,
    primary_provider_code: "crypto_primary",
  },
];

vi.mock("../services/accountService", () => ({
  accountService: {
    getActiveAccount: vi.fn().mockResolvedValue({
      id: 1,
      user_id: 1,
      account_number: "DEMO-1-ABCD",
      account_type: "DEMO",
      currency: "USD",
      balance: "10000.00000000",
      status: "ACTIVE",
      is_active: true,
      is_default: true,
      real_trading_enabled: false,
      created_at: "2026-12-06T00:00:00Z",
    }),
    switchAccountMode: vi.fn(),
  },
}));

vi.mock("../services/providerService", () => ({
  providerService: {
    listStatuses: vi.fn().mockResolvedValue([
      {
        code: "live_forex_primary",
        name: "Live Forex Primary Feed",
        category_scope: "FOREX",
        market_type: "LIVE",
        status: "UNAVAILABLE",
        connected: false,
        last_heartbeat_at: null,
        last_error: "No authorized feed configured",
      },
    ]),
  },
}));

describe("Trading Terminal UI/UX", () => {
  beforeEach(() => {
    useAuthStore.setState({
      accessToken: "test-token",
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
        created_at: "2026-12-06T00:00:00Z",
      },
      activeAccount: {
        id: 1,
        user_id: 1,
        account_number: "DEMO-1-ABCD",
        account_type: "DEMO",
        currency: "USD",
        balance: "10000.00000000",
        status: "ACTIVE",
        is_active: true,
        is_default: true,
        real_trading_enabled: false,
        created_at: "2026-12-06T00:00:00Z",
      },
    });

    useTerminalStore.setState({
      selectedAssetId: 1,
      tradeAmount: "10",
      expirySeconds: 60,
      confirmBeforeTrade: false,
      tradeState: "idle",
      tradeFeedback: null,
      indicatorPanelOpen: false,
      selectedIndicatorIds: [],
    });

    vi.spyOn(marketService, "listCategories").mockResolvedValue([
      { id: 1, code: "FOREX", name: "Currencies / Forex", description: null, sort_order: 1, status: "ACTIVE" },
      { id: 2, code: "CRYPTO", name: "Cryptocurrencies", description: null, sort_order: 2, status: "ACTIVE" },
    ]);
    vi.spyOn(marketService, "listAssets").mockResolvedValue({
      items: MOCK_ASSETS,
      total: MOCK_ASSETS.length,
    });
    vi.spyOn(marketService, "getAssetDetail").mockResolvedValue(MOCK_ASSETS[0]);
    vi.spyOn(marketService, "listFavorites").mockResolvedValue([1]);
    vi.spyOn(marketService, "addFavorite").mockResolvedValue([1, 3]);
    vi.spyOn(marketService, "removeFavorite").mockResolvedValue([]);
  });

  it("calculates decimal-safe payout values", () => {
    const res = calculatePotentialPayout("10", "85.00");
    expect(res.potentialProfit).toBe("8.50");
    expect(res.potentialReturn).toBe("18.50");

    const missing = calculatePotentialPayout("10", null);
    expect(missing.potentialProfit).toBeNull();
  });

  it("renders full terminal layout, chart controls, indicators, and trading panel", async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <TerminalLayout />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect((await screen.findAllByText(/10,000\.00 USD/i)).length).toBeGreaterThan(0);
    expect(screen.getByRole("button", { name: /REAL \(Locked\)/i })).toBeDisabled();
    expect(screen.getByLabelText(/Asset selection panel/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Trading control panel/i)).toBeInTheDocument();
    expect(screen.getByLabelText(/Bottom trading information panel/i)).toBeInTheDocument();

    // Open Indicator Panel and add SMA
    fireEvent.click(screen.getByRole("button", { name: /Indicators/i }));
    expect(screen.getByRole("dialog", { name: /Indicators panel/i })).toBeInTheDocument();
    const addButtons = screen.getAllByRole("button", { name: /^Add$/i });
    fireEvent.click(addButtons[0]);
    fireEvent.click(screen.getByLabelText(/Close indicators panel/i));

    // CALL / PUT interaction submits to tradeService.placeTrade
    const placeSpy = vi.spyOn(tradeService, "placeTrade").mockResolvedValue({
      id: 1,
      public_trade_id: "TRD-TEST001",
      user_id: 1,
      account_id: 1,
      asset_id: 1,
      asset_symbol: "EUR/USD",
      asset_category: "FOREX",
      provider_id: 1,
      account_type: "DEMO",
      market_type: "LIVE",
      direction: "CALL",
      amount: "10.00",
      currency: "USD",
      payout_percentage: "85.00",
      entry_price: "1.08520",
      entry_timestamp: "2026-12-06T10:00:00Z",
      expiry_duration: 60,
      expiry_timestamp: "2026-12-06T10:01:00Z",
      settlement_price: null,
      settlement_timestamp: null,
      profit_loss: null,
      total_return: null,
      status: "OPEN",
      result: null,
      created_at: "2026-12-06T10:00:00Z",
      updated_at: "2026-12-06T10:00:00Z",
    });

    const callBtn = screen.getByRole("button", { name: /CALL \/ Higher/i });
    fireEvent.click(callBtn);
    await waitFor(() => {
      expect(placeSpy).toHaveBeenCalled();
      expect(screen.getByText(/TRD-TEST001/i)).toBeInTheDocument();
    });
  });

  it("switches bottom panel tabs and collapses/expands", async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <TerminalLayout />
        </MemoryRouter>
      </QueryClientProvider>
    );

    fireEvent.click(screen.getByRole("tab", { name: /Trade History/i }));
    expect(
      await screen.findByText(/No settled trade history available/i)
    ).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText(/Collapse bottom panel/i));
    expect(
      screen.queryByText(/No settled trade history available/i)
    ).not.toBeInTheDocument();
  });
});
