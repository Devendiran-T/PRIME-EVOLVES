import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { BottomTradePanel } from "../features/terminal/components/BottomTradePanel";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import { HistoryPage } from "../pages/History/HistoryPage";
import { marketService } from "../services/marketService";
import { tradeService, type TradeRecord } from "../services/tradeService";
import { useAuthStore } from "../stores/useAuthStore";
import type { Asset } from "../types/market";

const ASSET: Asset = {
  id: 1,
  symbol: "EUR/USD",
  display_name: "EUR/USD",
  category_id: 1,
  category_code: "FOREX",
  category_name: "Forex",
  market_type: "LIVE",
  base_currency: "EUR",
  quote_currency: "USD",
  price_precision: 5,
  min_price_increment: "0.0000100000",
  is_tradable: true,
  is_active: true,
  status: "ACTIVE",
  supported_timeframes: ["1m"],
  supported_expiry_options: [60, 300],
  min_trade_amount: "1.00",
  max_trade_amount: "1000.00",
  payout_percentage: "85.00",
  last_data_update_at: null,
  primary_provider_code: "live_forex_primary",
};

const OPEN_TRADE: TradeRecord = {
  id: 101,
  public_trade_id: "TRD-OPEN-101",
  user_id: 1,
  account_id: 10,
  asset_id: 1,
  asset_symbol: "EUR/USD",
  asset_category: "FOREX",
  provider_id: 1,
  account_type: "DEMO",
  market_type: "LIVE",
  direction: "CALL",
  amount: "100.00",
  currency: "USD",
  payout_percentage: "85.00",
  entry_price: "1.08500",
  entry_timestamp: new Date().toISOString(),
  expiry_duration: 60,
  expiry_timestamp: new Date(Date.now() + 55000).toISOString(),
  settlement_price: null,
  settlement_timestamp: null,
  profit_loss: null,
  total_return: null,
  status: "OPEN",
  result: null,
  server_time: new Date().toISOString(),
  created_at: new Date().toISOString(),
  updated_at: new Date().toISOString(),
};

const SETTLED_TRADES: TradeRecord[] = [
  {
    ...OPEN_TRADE,
    id: 102,
    public_trade_id: "TRD-WIN-102",
    settlement_price: "1.08620",
    settlement_timestamp: new Date().toISOString(),
    profit_loss: "85.00",
    total_return: "185.00",
    status: "WON",
    result: "WIN",
  },
  {
    ...OPEN_TRADE,
    id: 103,
    public_trade_id: "TRD-DRAW-103",
    settlement_price: "1.08500",
    settlement_timestamp: new Date().toISOString(),
    profit_loss: "0.00",
    total_return: "100.00",
    status: "DRAW",
    result: "DRAW",
  },
];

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

describe("PRD 09 Demo Execution Engine Monitoring & History UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      accessToken: "tok",
      isInitializing: false,
      activeAccount: {
        id: 10,
        user_id: 1,
        account_number: "DEMO-1-001",
        account_type: "DEMO",
        currency: "USD",
        balance: "9900.00",
        status: "ACTIVE",
        is_active: true,
        is_default: true,
        real_trading_enabled: false,
        created_at: new Date().toISOString(),
      },
    });
    useTerminalStore.setState({
      bottomTab: "open_trades",
      bottomExpanded: true,
    });

    vi.spyOn(marketService, "getAssetQuote").mockResolvedValue({
      asset_id: 1,
      symbol: "EUR/USD",
      category: "FOREX",
      market_type: "LIVE",
      provider: "live_forex_primary",
      price: "1.08580",
      bid: "1.08578",
      ask: "1.08582",
      timestamp: new Date().toISOString(),
      status: "CONNECTED",
      is_stale: false,
      message: null,
    });
    vi.spyOn(tradeService, "listOpenTrades").mockResolvedValue({
      items: [OPEN_TRADE],
      total: 1,
    });
    vi.spyOn(tradeService, "listTradeHistory").mockResolvedValue({
      items: SETTLED_TRADES,
      total: 2,
    });
    vi.spyOn(tradeService, "getDemoAccount").mockResolvedValue({
      account_id: 10,
      account_number: "DEMO-1-001",
      account_type: "DEMO",
      currency: "USD",
      status: "ACTIVE",
      available_balance: "9900.00",
      reserved_balance: "100.00",
      total_balance: "10000.00",
      open_trade_count: 1,
      completed_trade_count: 2,
      real_trading_enabled: false,
      created_at: new Date().toISOString(),
    });
    vi.spyOn(tradeService, "getDemoLedger").mockResolvedValue({
      items: [
        {
          id: 1,
          user_id: 1,
          account_id: 10,
          trade_id: 102,
          transaction_type: "TRADE_WIN_CREDIT",
          display_type: "DEMO_TRADE_WIN",
          amount: "185.00",
          balance_before: "9815.00",
          balance_after: "10000.00",
          reference_id: "settle:102",
          description: "Winning demo trade return credited",
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
      limit: 25,
      offset: 0,
    });
    vi.spyOn(tradeService, "getDemoTradeDetail").mockResolvedValue({
      ...SETTLED_TRADES[0],
      provider_name: "Live Forex Primary Feed",
      snapshots: [],
      events: [
        {
          id: 1,
          event_type: "TRADE_OPENED",
          previous_status: "ACCEPTED",
          new_status: "OPEN",
          event_payload: null,
          created_at: new Date().toISOString(),
        },
        {
          id: 2,
          event_type: "TRADE_WON",
          previous_status: "SETTLING",
          new_status: "WON",
          event_payload: null,
          created_at: new Date().toISOString(),
        },
      ],
      ledger_entries: [
        {
          id: 1,
          user_id: 1,
          account_id: 10,
          trade_id: 102,
          transaction_type: "TRADE_WIN_CREDIT",
          display_type: "DEMO_TRADE_WIN",
          amount: "185.00",
          balance_before: "9815.00",
          balance_after: "10000.00",
          reference_id: "settle:102",
          description: "Win credit",
          created_at: new Date().toISOString(),
        },
      ],
    });
  });

  it("displays live indicative movement on open trades, REFUNDED history filter, detail timeline/ledger, and Account & Ledger summary", async () => {
    renderWithQuery(
      <BottomTradePanel selectedAsset={ASSET} onRefresh={vi.fn()} />
    );

    expect(await screen.findByText("TRD-OPEN-101")).toBeInTheDocument();
    expect(await screen.findByText(/In Money \(Indicative\)/i)).toBeInTheDocument();

    // Switch to Trade History tab and open detail modal
    fireEvent.click(screen.getByRole("tab", { name: /Trade History/i }));
    expect(await screen.findByText("TRD-WIN-102")).toBeInTheDocument();
    expect(screen.getAllByText("REFUNDED").length).toBeGreaterThanOrEqual(2);

    // Filter by REFUNDED
    fireEvent.click(screen.getByRole("button", { name: /^REFUNDED$/i }));
    expect(screen.queryByText("TRD-WIN-102")).not.toBeInTheDocument();
    expect(screen.getByText("TRD-DRAW-103")).toBeInTheDocument();

    // Back to ALL & click TRD-WIN-102 to open detail modal with timeline & ledger
    fireEvent.click(screen.getByRole("button", { name: /^ALL$/i }));
    fireEvent.click(screen.getByText("TRD-WIN-102"));
    expect(
      await screen.findByText(/Execution Timeline/i)
    ).toBeInTheDocument();
    expect(screen.getByText("TRADE_WON")).toBeInTheDocument();
    expect(screen.getByText("DEMO_TRADE_WIN")).toBeInTheDocument();
    fireEvent.click(screen.getByLabelText("Close trade detail"));

    // Switch to Account & Ledger tab
    fireEvent.click(screen.getByRole("tab", { name: /Account & Ledger/i }));
    expect(
      await screen.findByText(/Available Virtual Balance/i)
    ).toBeInTheDocument();
    expect(screen.getByText("100.00 USD")).toBeInTheDocument();
    expect(await screen.findByText("settle:102")).toBeInTheDocument();
  });

  it("renders Demo Trading History page with filters and DEMO markers", async () => {
    const histSpy = vi
      .spyOn(tradeService, "listDemoHistory")
      .mockResolvedValue({
        items: SETTLED_TRADES,
        total: 2,
      });

    renderWithQuery(<HistoryPage />);
    expect(await screen.findByText("TRD-WIN-102")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /^Won$/i }));
    await waitFor(() =>
      expect(histSpy).toHaveBeenCalledWith(
        expect.objectContaining({ status: "WON" })
      )
    );
  });
});
