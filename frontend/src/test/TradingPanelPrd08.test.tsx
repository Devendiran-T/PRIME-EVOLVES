import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { MobileTerminalLayout } from "../features/terminal/components/MobileTerminalLayout";
import { TradingPanel } from "../features/terminal/components/TradingPanel";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import { calculatePotentialPayout } from "../features/terminal/utils/payout";
import { marketService } from "../services/marketService";
import { tradeService } from "../services/tradeService";
import { useAuthStore } from "../stores/useAuthStore";
import type { Asset } from "../types/market";

const LIVE_ASSET: Asset = {
  id: 1,
  symbol: "EUR/USD",
  display_name: "EUR / US Dollar",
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
  supported_timeframes: ["1m", "5m"],
  supported_expiry_options: [30, 60, 120, 300],
  min_trade_amount: "1.00000000",
  max_trade_amount: "1000.00000000",
  payout_percentage: "85.00",
  last_data_update_at: null,
  primary_provider_code: "live_forex_primary",
};

const OTC_MISSING_PAYOUT_ASSET: Asset = {
  ...LIVE_ASSET,
  id: 2,
  symbol: "EUR/USD-OTC",
  display_name: "EUR / USD (OTC)",
  market_type: "OTC",
  payout_percentage: null,
};

function renderWithQuery(ui: React.ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 08 Trading Panel & Order Configuration", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      accessToken: "test-token",
      isInitializing: false,
      activeAccount: {
        id: 10,
        user_id: 1,
        account_number: "DEMO-1-001",
        account_type: "DEMO",
        currency: "USD",
        balance: "500.00",
        status: "ACTIVE",
        is_active: true,
        is_default: true,
        real_trading_enabled: false,
        created_at: "2026-12-08T00:00:00Z",
      },
    });
    useTerminalStore.setState({
      selectedAssetId: 1,
      panelAccountMode: "DEMO",
      tradeAmount: "100",
      expirySeconds: 60,
      timeframe: "1m",
      confirmBeforeTrade: true,
      pendingDirection: null,
      tradeState: "idle",
      tradeFeedback: null,
      mobileTradeSheetOpen: false,
    });

    vi.spyOn(marketService, "getAssetQuote").mockResolvedValue({
      asset_id: 1,
      symbol: "EUR/USD",
      category: "FOREX",
      market_type: "LIVE",
      provider: "live_forex_primary",
      price: "1.08520",
      bid: "1.08518",
      ask: "1.08522",
      timestamp: "2026-12-08T09:00:00Z",
      status: "CONNECTED",
      is_stale: false,
      message: null,
    });
    vi.spyOn(tradeService, "listOpenTrades").mockResolvedValue({
      items: [],
      total: 0,
    });
    vi.spyOn(tradeService, "getTradingConfig").mockResolvedValue({
      demo_trading_enabled: true,
      real_trading_enabled: false,
      supported_expiries: [30, 60, 120, 180, 300, 600, 900, 1800],
      suggested_amounts: [100, 250, 500, 1000],
      quick_amounts: [10, 25, 50, 100, 250, 500, 1000],
      default_amount: "100.00",
      amount_precision: 2,
      max_quote_age_seconds: 60,
      draw_policy: "REFUND_STAKE",
      settlement_retry_limit: 5,
      payout_disclaimer: "Not guaranteed.",
    });
    vi.spyOn(tradeService, "getAssetConfiguration").mockResolvedValue({
      asset_id: 1,
      symbol: "EUR/USD",
      display_name: "EUR / US Dollar",
      category_code: "FOREX",
      market_type: "LIVE",
      is_tradable: true,
      status: "ACTIVE",
      supported_expiries: [30, 60, 120, 300],
      payout_percentage: "85.00",
      payout_available: true,
      minimum_amount: "1.00",
      maximum_amount: "1000.00",
      amount_precision: 2,
      suggested_amounts: [100, 250, 500, 1000],
      draw_policy: "REFUND_STAKE",
      payout_note: "Configured",
    });
    vi.spyOn(tradeService, "getAssetPayout").mockResolvedValue({
      asset_id: 1,
      symbol: "EUR/USD",
      market_mode: "LIVE",
      account_type: "DEMO",
      expiry_seconds: 60,
      payout_available: true,
      payout_percentage: "85.00",
      draw_policy: "REFUND_STAKE",
      message: "Configured 85.00%",
      disclaimer: "Not guaranteed.",
    });
  });

  it("validates trade amounts, decimal precision, quick presets, clear, and insufficient demo balance", async () => {
    renderWithQuery(<TradingPanel asset={LIVE_ASSET} connectionStatus="connected" />);

    expect((await screen.findAllByText("85%")).length).toBeGreaterThan(0);
    expect(screen.getByText("185.00 USD")).toBeInTheDocument();

    const input = screen.getByLabelText("Trade amount");

    // 3 decimals rejected
    fireEvent.change(input, { target: { value: "10.125" } });
    expect(
      screen.getByText(/cannot exceed 2 decimal places/i)
    ).toBeInTheDocument();

    // Non-numeric rejected
    fireEvent.change(input, { target: { value: "abc" } });
    expect(screen.getByText(/Enter a valid numeric trade amount/i)).toBeInTheDocument();

    // Zero rejected
    fireEvent.change(input, { target: { value: "0" } });
    expect(screen.getByText(/must be greater than zero/i)).toBeInTheDocument();

    // Balance is 500 -> entering 600 triggers insufficient demo balance
    fireEvent.change(input, { target: { value: "600" } });
    expect(screen.getByText(/Insufficient demo balance/i)).toBeInTheDocument();

    // Quick preset 250 updates amount & payout math (462.50 USD)
    fireEvent.click(screen.getByRole("button", { name: "250" }));
    expect(useTerminalStore.getState().tradeAmount).toBe("250");
    expect(screen.getByText("462.50 USD")).toBeInTheDocument();

    // Clear button empties amount
    fireEvent.click(screen.getByLabelText("Clear trade amount"));
    expect(useTerminalStore.getState().tradeAmount).toBe("");
  });

  it("keeps expiry independent of chart timeframe changes", () => {
    renderWithQuery(<TradingPanel asset={LIVE_ASSET} connectionStatus="connected" />);

    // Select 5m (300s) via dropdown
    fireEvent.change(screen.getByLabelText("Trade expiry selector"), {
      target: { value: "300" },
    });
    expect(useTerminalStore.getState().expirySeconds).toBe(300);

    // Changing chart timeframe from 1m -> 5m -> 15m leaves expiry untouched
    useTerminalStore.getState().setTimeframe("5m");
    useTerminalStore.getState().setTimeframe("15m");
    expect(useTerminalStore.getState().expirySeconds).toBe(300);
  });

  it("shows Payout unavailable when asset payout config is missing", () => {
    vi.spyOn(tradeService, "getAssetPayout").mockResolvedValue({
      asset_id: 2,
      symbol: "EUR/USD-OTC",
      market_mode: "OTC",
      account_type: "DEMO",
      expiry_seconds: 60,
      payout_available: false,
      payout_percentage: null,
      draw_policy: "REFUND_STAKE",
      message: "Payout unavailable",
      disclaimer: "Not guaranteed.",
    });
    expect(calculatePotentialPayout("100", null).potentialProfit).toBeNull();
    renderWithQuery(
      <TradingPanel asset={OTC_MISSING_PAYOUT_ASSET} connectionStatus="unavailable" />
    );
    expect(screen.getByText(/Payout unavailable/i)).toBeInTheDocument();
  });

  it("opens OrderPreviewModal on CALL/PUT, cancels cleanly without submitting, and hands off confirmed DEMO orders", async () => {
    useTerminalStore.setState({ confirmBeforeTrade: true });
    const previewSpy = vi.spyOn(tradeService, "previewOrder").mockResolvedValue({
      valid: true,
      can_execute_demo: true,
      blocking_reason: null,
      validation_errors: [],
      asset_id: 1,
      asset_symbol: "EUR/USD",
      asset_name: "EUR / US Dollar",
      category_code: "FOREX",
      market_mode: "LIVE",
      account_id: 10,
      account_type: "DEMO",
      currency: "USD",
      available_balance: "500.00",
      direction: "CALL",
      amount: "100.00",
      expiry_seconds: 60,
      reference_price: "1.08520",
      market_data_timestamp: "2026-12-08T09:00:00Z",
      quote_status: "CONNECTED",
      is_quote_fresh: true,
      payout_available: true,
      payout_percentage: "85.00",
      potential_profit: "85.00",
      potential_return: "185.00",
      disclaimer: "Not guaranteed.",
    });

    const submitSpy = vi.spyOn(tradeService, "submitDemoOrder").mockResolvedValue({
      order_request_id: 11,
      idempotency_key: "key-1",
      status: "HANDED_OFF",
      message: "Demo order handed off.",
      trade: {
        id: 99,
        public_trade_id: "TRD-PRD08-OK",
        user_id: 1,
        account_id: 10,
        asset_id: 1,
        asset_symbol: "EUR/USD",
        asset_category: "FOREX",
        provider_id: 1,
        account_type: "DEMO",
        market_type: "LIVE",
        direction: "PUT",
        amount: "100.00",
        currency: "USD",
        payout_percentage: "85.00",
        entry_price: "1.08520",
        entry_timestamp: "2026-12-08T09:00:00Z",
        expiry_duration: 60,
        expiry_timestamp: "2026-12-08T09:01:00Z",
        settlement_price: null,
        settlement_timestamp: null,
        profit_loss: null,
        total_return: null,
        status: "OPEN",
        result: null,
        created_at: "2026-12-08T09:00:00Z",
        updated_at: "2026-12-08T09:00:00Z",
      },
    });

    renderWithQuery(<TradingPanel asset={LIVE_ASSET} connectionStatus="connected" />);

    // Click CALL -> opens Order Preview (does NOT submit yet!)
    fireEvent.click(screen.getByRole("button", { name: /CALL \/ Higher/i }));
    expect(
      await screen.findByRole("dialog", { name: /Order Preview and Confirmation/i })
    ).toBeInTheDocument();
    await waitFor(() => expect(previewSpy).toHaveBeenCalledTimes(1));
    expect(submitSpy).not.toHaveBeenCalled();

    // Cancel closes dialog without submitting
    fireEvent.click(screen.getByRole("button", { name: /^Cancel$/i }));
    expect(
      screen.queryByRole("dialog", { name: /Order Preview and Confirmation/i })
    ).not.toBeInTheDocument();
    expect(submitSpy).not.toHaveBeenCalled();

    // Select PUT and Confirm Demo Trade -> hands off
    previewSpy.mockResolvedValueOnce({
      valid: true,
      can_execute_demo: true,
      blocking_reason: null,
      validation_errors: [],
      asset_id: 1,
      asset_symbol: "EUR/USD",
      asset_name: "EUR / US Dollar",
      category_code: "FOREX",
      market_mode: "LIVE",
      account_id: 10,
      account_type: "DEMO",
      currency: "USD",
      available_balance: "500.00",
      direction: "PUT",
      amount: "100.00",
      expiry_seconds: 60,
      reference_price: "1.08520",
      market_data_timestamp: "2026-12-08T09:00:00Z",
      quote_status: "CONNECTED",
      is_quote_fresh: true,
      payout_available: true,
      payout_percentage: "85.00",
      potential_profit: "85.00",
      potential_return: "185.00",
      disclaimer: "Not guaranteed.",
    });

    fireEvent.click(screen.getByRole("button", { name: /PUT \/ Lower/i }));
    const confirmBtn = await screen.findByRole("button", {
      name: /Confirm Demo Trade/i,
    });
    await waitFor(() => expect(confirmBtn).not.toBeDisabled());
    fireEvent.click(confirmBtn);

    await waitFor(() => expect(submitSpy).toHaveBeenCalledTimes(1));
    expect(await screen.findByText(/TRD-PRD08-OK/i)).toBeInTheDocument();
  });

  it("blocks real-money execution visibly without silently switching to DEMO, and supports mobile quick sheets", () => {
    renderWithQuery(
      <>
        <TradingPanel asset={LIVE_ASSET} connectionStatus="connected" />
        <MobileTerminalLayout
          selectedAsset={LIVE_ASSET}
          connectionStatus="connected"
        />
      </>
    );

    // Switch to LIVE (Locked)
    fireEvent.click(screen.getByRole("button", { name: /LIVE \(Locked\)/i }));
    expect(
      screen.getByText(/Real-money execution is disabled until regulatory authorization/i)
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /CALL \/ Higher/i })).toBeDisabled();
    expect(screen.getByRole("button", { name: /PUT \/ Lower/i })).toBeDisabled();

    // Mobile quick bar shows balance and opens Amount sheet cleanly
    fireEvent.click(screen.getByLabelText("Select mobile trade amount"));
    expect(
      screen.getByRole("dialog", { name: /Mobile trading bottom sheet/i })
    ).toBeInTheDocument();
  });
});
