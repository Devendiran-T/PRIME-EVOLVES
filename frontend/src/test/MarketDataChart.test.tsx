import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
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
  supported_timeframes: ["1m", "2m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"],
  supported_expiry_options: [60, 120, 300],
  min_trade_amount: "1.00",
  max_trade_amount: "1000.00",
  payout_percentage: "85.00",
  last_data_update_at: null,
  primary_provider_code: "crypto_primary",
};

describe("Market Data & Chart Integration (PRD 06)", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    useTerminalStore.setState({
      timeframe: "1m",
      expirySeconds: 60,
      chartType: "candlestick",
      zoomLevel: 100,
      chartResetNonce: 0,
      crosshairEnabled: true,
      chartSettingsOpen: false,
      chartPreferences: {
        displayTimezone: "UTC",
        showGrid: true,
        showPriceScale: true,
        showTimeScale: true,
        showLastPriceLine: true,
        upColor: "#20C997",
        downColor: "#F05D5E",
        backgroundColor: "#050505",
      },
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

  it("loads historical candles and displays live price, movement, & stale warning", async () => {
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

  it("supports Candlestick/Line/Area switching, independent timeframes, zoom/reset, and persisted preferences", async () => {
    vi.spyOn(marketService, "getAssetQuote").mockResolvedValue({
      asset_id: 4,
      symbol: "BTC/USD",
      category: "CRYPTO",
      market_type: "LIVE",
      provider: "crypto_primary",
      price: "96500.00",
      bid: null,
      ask: null,
      timestamp: "2026-12-06T10:00:00Z",
      status: "CONNECTED",
      is_stale: false,
    });

    const candlesSpy = vi.spyOn(marketService, "getAssetCandles").mockResolvedValue({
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
          volume: null,
          provider: "crypto_primary",
        },
      ],
    });
    const savePrefsSpy = vi
      .spyOn(marketService, "saveChartPreferences")
      .mockResolvedValue({
        selected_asset_id: 4,
        selected_market_type: "LIVE",
        chart_type: "area",
        timeframe: "5m",
        display_timezone: "America/New_York",
        show_grid: true,
        show_crosshair: true,
        show_price_scale: true,
        show_time_scale: true,
        show_last_price_line: true,
        up_color: "#20C997",
        down_color: "#F05D5E",
        background_color: "#050505",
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
      "Type: candlestick"
    );

    // Switch chart type -> Area
    fireEvent.change(screen.getByLabelText(/Chart type/i), {
      target: { value: "area" },
    });
    expect(screen.getByTestId("mock-chart-canvas")).toHaveTextContent("Type: area");

    // Unsupported sub-minute timeframe 5s is disabled
    expect(screen.getByRole("button", { name: /^5s$/i })).toBeDisabled();

    // Switching timeframe to 5m does NOT change expirySeconds (60s stays 60s)
    fireEvent.click(screen.getByRole("button", { name: /^5m$/i }));
    await waitFor(() => {
      expect(candlesSpy).toHaveBeenCalledWith(4, "5m", "LIVE", 120);
    });
    expect(useTerminalStore.getState().expirySeconds).toBe(60);

    // Zoom in & Reset chart view
    fireEvent.click(screen.getByLabelText(/^Zoom in$/i));
    expect(useTerminalStore.getState().zoomLevel).toBe(115);
    fireEvent.click(screen.getByLabelText(/^Reset zoom$/i));
    expect(useTerminalStore.getState().zoomLevel).toBe(100);
    expect(useTerminalStore.getState().chartResetNonce).toBe(1);

    // Open Chart Preferences & update Display Timezone
    fireEvent.click(screen.getByLabelText(/Chart settings/i));
    fireEvent.change(screen.getByLabelText(/Display Timezone/i), {
      target: { value: "America/New_York" },
    });
    expect(useTerminalStore.getState().chartPreferences.displayTimezone).toBe(
      "America/New_York"
    );
    expect(savePrefsSpy).toHaveBeenCalledWith(
      expect.objectContaining({ display_timezone: "America/New_York" })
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
