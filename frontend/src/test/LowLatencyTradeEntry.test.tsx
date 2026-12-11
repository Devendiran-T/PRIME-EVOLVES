import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TradingPanel } from "../features/terminal/components/TradingPanel";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import { accountService } from "../services/accountService";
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
  primary_provider_code: "quotex_live",
};

function renderPanel() {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>
        <TradingPanel asset={LIVE_ASSET} />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("Ultra-Low-Latency Trade Entry", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      activeAccount: {
        id: 1,
        user_id: 1,
        account_number: "DEM-100",
        account_type: "DEMO",
        currency: "USD",
        balance: "1000.00",
        status: "ACTIVE",
        is_active: true,
        is_default: true,
        real_trading_enabled: false,
        created_at: new Date().toISOString(),
      },
    });
    useTerminalStore.setState({
      panelAccountMode: "DEMO",
      expirySeconds: 60,
      expiryMode: "duration",
      tradeAmount: "50",
      confirmBeforeTrade: false,
      tradeState: "idle",
      tradeFeedback: null,
      pendingDirection: null,
    });

    vi.spyOn(tradeService, "getTradingConfig").mockResolvedValue({
      demo_mode_active: true,
      real_trading_enabled: false,
      default_expiry_seconds: 60,
      supported_expiries: [30, 60, 120, 300],
      suggested_amounts: [50, 100, 250],
      minimum_trade_amount: "1.00",
      maximum_trade_amount: "1000.00",
      confirm_before_trade_default: false,
      draw_policy: "REFUND",
      disclaimer: "Demo only",
    } as never);
    vi.spyOn(tradeService, "getAssetConfiguration").mockResolvedValue({
      asset_id: 1,
      symbol: "EUR/USD",
      display_name: "EUR / US Dollar",
      category_code: "FOREX",
      market_type: "LIVE",
      is_tradable: true,
      status: "ACTIVE",
      minimum_amount: "1.00",
      maximum_amount: "1000.00",
      amount_precision: 2,
      supported_expiries: [30, 60, 120, 300],
      suggested_amounts: [50, 100, 250],
      payout_percentage: "85.00",
      payout_available: true,
      draw_policy: "REFUND",
      payout_note: "Demo payout",
    });
    vi.spyOn(tradeService, "getAssetPayout").mockResolvedValue({
      asset_id: 1,
      symbol: "EUR/USD",
      account_type: "DEMO",
      market_mode: "LIVE",
      expiry_seconds: 60,
      payout_percentage: "85.00",
      payout_available: true,
      draw_policy: "REFUND",
      message: "Demo payout",
      disclaimer: "Demo only",
    });
    vi.spyOn(tradeService, "listOpenTrades").mockResolvedValue({ items: [], total: 0 });
    vi.spyOn(marketService, "getAssetQuote").mockResolvedValue({
      asset_id: 1,
      symbol: "EUR/USD",
      category: "FOREX",
      market_type: "LIVE",
      provider: "quotex_live",
      price: "1.08500",
      bid: "1.08499",
      ask: "1.08501",
      timestamp: new Date().toISOString(),
      status: "CONNECTED",
      is_stale: false,
      message: null,
    });
  });

  it("prevents duplicate requests on rapid repeated CALL clicks and shows accepted without waiting on account refresh", async () => {
    let resolveOrder!: (val: unknown) => void;
    const orderPromise = new Promise((resolve) => {
      resolveOrder = resolve;
    });
    const submitSpy = vi
      .spyOn(tradeService, "submitDemoOrder")
      .mockReturnValue(orderPromise as never);

    // Deliberately never resolve getActiveAccount to prove UI does not block on it
    vi.spyOn(accountService, "getActiveAccount").mockReturnValue(
      new Promise(() => {})
    );

    renderPanel();

    const callBtn = await screen.findByRole("button", { name: /CALL \/ Higher/i });
    fireEvent.click(callBtn);
    fireEvent.click(callBtn);
    fireEvent.click(callBtn);

    expect(submitSpy).toHaveBeenCalledTimes(1);

    resolveOrder({
      trade: {
        id: 10,
        public_trade_id: "TRD-FAST001",
        user_id: 1,
        account_id: 1,
        asset_id: 1,
        asset_symbol: "EUR/USD",
        asset_category: "FOREX",
        provider_id: 1,
        account_type: "DEMO",
        market_type: "LIVE",
        direction: "CALL",
        amount: "50.00",
        currency: "USD",
        payout_percentage: "85.00",
        entry_price: "1.08500",
        entry_timestamp: new Date().toISOString(),
        expiry_duration: 60,
        expiry_timestamp: new Date(Date.now() + 60000).toISOString(),
        settlement_price: null,
        settlement_timestamp: null,
        profit_loss: null,
        total_return: null,
        status: "OPEN",
        result: null,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
      account_balance: "950.00",
      execution_mode: "DEMO",
    });

    await waitFor(() => {
      expect(screen.getByText(/TRD-FAST001/i)).toBeInTheDocument();
    });
  });
});
