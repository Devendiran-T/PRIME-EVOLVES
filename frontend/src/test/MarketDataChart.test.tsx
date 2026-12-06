import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ChartContainer } from "../features/terminal/components/ChartContainer";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import { toHeikinAshi } from "../features/terminal/utils/heikinAshi";
import { marketService } from "../services/marketService";
import type { Asset } from "../types/market";

vi.mock("../features/terminal/components/LightweightChartCanvas", () => ({
  LightweightChartCanvas: ({
    candles,
    chartType,
  }: {
    candles: unknown[];
    chartType: string;
  }) => (
    <div data-testid="mock-chart-canvas">
      Candles: {candles.length} | Type: {chartType}
    </div>
  ),
}));

const LIVE_BTC: Asset = {
  id: 4,
  symbol: "BTC/USD",
  display_name: "Bitcoin / USD",
  category_id: 2,
  category_code: "CRYPTO",
  category_name: "Cryptocurrencies",
  market_type: "LIVE",
  base_currency: "BTC",
  quote_currency: "USD",
  price_precision: 2,
  min_price_increment: "0.01",
  is_tradable: true,
  is_active: true,
  status: "ACTIVE",
  supported_timeframes: ["1m", "2m", "5m"],
  supported_expiry_options: [60, 120, 300],
  min_trade_amount: "1.00",
  max_trade_amount: "1000.00",
  payout_percentage: "85.00",
  last_data_update_at: null,
  primary_provider_code: "crypto_primary",
};

describe("Market Data & Chart Integration", () => {
  beforeEach(() => {
    useTerminalStore.setState({
      timeframe: "1m",
      chartType: "candlestick",
      zoomLevel: 100,
      crosshairEnabled: true,
    });
  });

  it("computes accurate Heikin-Ashi candles", () => {
    const ha = toHeikinAshi([
      { time: 1000, open: 100, high: 110, low: 95, close: 105 },
      { time: 1060, open: 105, high: 115, low: 102, close: 112 },
    ]);
    expect(ha).toHaveLength(2);
    expect(ha[0].close).toBeCloseTo(102.5);
    expect(ha[0].open).toBeCloseTo(102.5);
    expect(ha[1].open).toBeCloseTo(102.5);
    expect(ha[1].close).toBeCloseTo(108.5);
  });

  it("loads historical candles and displays live price & stale warning", async () => {
    vi.spyOn(marketService, "getAssetQuote").mockResolvedValue({
      asset_id: 4,
      symbol: "BTC/USD",
      category: "CRYPTO",
      market_type: "LIVE",
      provider: "crypto_primary",
      price: "96500.25",
      bid: "96500.00",
      ask: "96500.50",
      timestamp: "2026-12-06T10:00:00Z",
      status: "STALE",
      is_stale: true,
    });

    vi.spyOn(marketService, "getAssetCandles").mockResolvedValue({
      asset_id: 4,
      symbol: "BTC/USD",
      market_type: "LIVE",
      timeframe: "1m",
      provider: "crypto_primary",
      status: "CONNECTED",
      candles: [
        {
          asset_id: 4,
          market_type: "LIVE",
          timeframe: "1m",
          time: "2026-12-06T10:00:00Z",
          open: "96400",
          high: "96550",
          low: "96350",
          close: "96500",
          volume: "5.0",
          provider: "crypto_primary",
        },
      ],
    });

    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <ChartContainer
            asset={LIVE_BTC}
            isLoading={false}
            connectionStatus="connected"
          />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(await screen.findByTestId("mock-chart-canvas")).toHaveTextContent(
      "Candles: 1"
    );
    expect(await screen.findByText(/Price: 96500\.25/i)).toBeInTheDocument();
    expect(await screen.findByRole("alert")).toHaveTextContent(
      /Stale quote warning/i
    );
  });

  it("shows unavailable state when OTC feed has no candles", async () => {
    vi.spyOn(marketService, "getAssetQuote").mockResolvedValue({
      asset_id: 3,
      symbol: "EUR/USD-OTC",
      category: "FOREX",
      market_type: "OTC",
      provider: "otc_authorized_primary",
      price: null,
      bid: null,
      ask: null,
      timestamp: null,
      status: "UNAVAILABLE",
      is_stale: false,
    });

    vi.spyOn(marketService, "getAssetCandles").mockResolvedValue({
      asset_id: 3,
      symbol: "EUR/USD-OTC",
      market_type: "OTC",
      timeframe: "1m",
      provider: "otc_authorized_primary",
      status: "UNAVAILABLE",
      candles: [],
    });

    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <ChartContainer
            asset={{
              ...LIVE_BTC,
              id: 3,
              symbol: "EUR/USD-OTC",
              market_type: "OTC",
              is_tradable: false,
            }}
            isLoading={false}
            connectionStatus="unavailable"
          />
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(
      await screen.findByText(/Authorized OTC data feed is not configured/i)
    ).toBeInTheDocument();
  });
});
