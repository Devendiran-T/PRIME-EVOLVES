import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TerminalHeader } from "../features/terminal/components/TerminalHeader";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import { MarketsPage } from "../pages/Markets/MarketsPage";
import { WatchlistPage } from "../pages/Watchlist/WatchlistPage";
import { marketService } from "../services/marketService";
import { useAuthStore } from "../stores/useAuthStore";
import type { Asset, AssetCategory, FavoriteAssetItem } from "../types/market";

const MOCK_CATEGORIES: AssetCategory[] = [
  { id: 1, code: "FOREX", name: "Currencies / Forex", description: null, sort_order: 1, status: "ACTIVE" },
  { id: 2, code: "CRYPTO", name: "Cryptocurrencies", description: null, sort_order: 2, status: "ACTIVE" },
  { id: 3, code: "COMMODITIES", name: "Commodities", description: null, sort_order: 3, status: "ACTIVE" },
  { id: 4, code: "STOCKS", name: "Stocks", description: null, sort_order: 4, status: "ACTIVE" },
  { id: 5, code: "INDICES", name: "Indices", description: null, sort_order: 5, status: "ACTIVE" },
];

const LIVE_EUR: Asset = {
  id: 1,
  symbol: "EUR/USD",
  display_name: "EUR/USD",
  category_id: 1,
  category_code: "FOREX",
  category_name: "Currencies / Forex",
  market_type: "LIVE",
  base_currency: "EUR",
  quote_currency: "USD",
  exchange: "FX",
  price_precision: 5,
  min_price_increment: "0.0000100000",
  is_tradable: true,
  is_active: true,
  status: "ACTIVE",
  supported_timeframes: ["1m", "5m"],
  supported_expiry_options: [60, 300],
  min_trade_amount: "1.00000000",
  max_trade_amount: "1000.00000000",
  payout_percentage: "85.00",
  last_data_update_at: "2026-12-08T10:00:00Z",
  primary_provider_code: "live_forex_primary",
  provider_name: "Live Forex Primary Feed",
  provider_status: "UNAVAILABLE",
  latest_price: "1.08420",
  price_change_pct: "0.42",
};

const LIVE_BTC: Asset = {
  id: 2,
  symbol: "BTC/USD",
  display_name: "Bitcoin / USD",
  category_id: 2,
  category_code: "CRYPTO",
  category_name: "Cryptocurrencies",
  market_type: "LIVE",
  base_currency: "BTC",
  quote_currency: "USD",
  exchange: "COINBASE",
  price_precision: 2,
  min_price_increment: "0.0100000000",
  is_tradable: true,
  is_active: true,
  status: "ACTIVE",
  supported_timeframes: ["1m", "15m"],
  supported_expiry_options: [60, 300],
  min_trade_amount: "1.00000000",
  max_trade_amount: "1000.00000000",
  payout_percentage: "85.00",
  last_data_update_at: "2026-12-08T10:01:00Z",
  primary_provider_code: "crypto_primary",
  provider_name: "Cryptocurrency Primary Feed",
  provider_status: "CONNECTED",
  latest_price: "61200.00",
  price_change_pct: "2.15",
};

const OTC_EUR: Asset = {
  id: 3,
  symbol: "EUR/USD-OTC",
  display_name: "EUR/USD (OTC)",
  category_id: 1,
  category_code: "FOREX",
  category_name: "Currencies / Forex",
  market_type: "OTC",
  base_currency: "EUR",
  quote_currency: "USD",
  exchange: "OTC",
  price_precision: 5,
  min_price_increment: "0.0000100000",
  is_tradable: false,
  is_active: true,
  status: "UNAVAILABLE",
  supported_timeframes: ["1m", "5m"],
  supported_expiry_options: [60, 300],
  min_trade_amount: "1.00000000",
  max_trade_amount: "1000.00000000",
  payout_percentage: null,
  last_data_update_at: null,
  primary_provider_code: "otc_authorized_primary",
  provider_name: "Authorized OTC Feed",
  provider_status: "UNAVAILABLE",
  latest_price: null,
  price_change_pct: null,
};

function renderWithRouter(ui: React.ReactElement, initialEntries = ["/"]) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 05 Asset Explorer, Watchlist & Multi-Asset Tabs", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({
      accessToken: "test-token",
      isInitializing: false,
      user: {
        id: 1,
        email: "trader@example.com",
        full_name: "Alex Morgan",
        phone: null,
        country: "GB",
        status: "ACTIVE",
        email_verified: true,
        roles: ["USER"],
        last_login_at: null,
        created_at: "2026-12-08T00:00:00Z",
      },
    });
    useTerminalStore.setState({
      selectedAssetId: null,
      openAssetTabs: [],
      recentAssets: [],
      timeframe: "1m",
    });
  });

  it("renders Asset Explorer categories, LIVE/OTC isolation, search, details, and terminal integration", async () => {
    vi.spyOn(marketService, "listCategories").mockResolvedValue(MOCK_CATEGORIES);
    vi.spyOn(marketService, "getMarketFeedStatus").mockResolvedValue({
      live_available: true,
      otc_available: false,
      live_providers_total: 5,
      live_providers_connected: 1,
      otc_providers_total: 1,
      otc_providers_connected: 0,
      message: "OTC unavailable until authorized provider configured.",
      last_updated_at: "2026-12-08T10:01:00Z",
      providers: [],
    });
    vi.spyOn(marketService, "listFavorites").mockResolvedValue([1]);
    vi.spyOn(marketService, "getAssetDetail").mockResolvedValue(LIVE_BTC);
    const listAssetsSpy = vi
      .spyOn(marketService, "listAssets")
      .mockImplementation(async (params) => {
        const items =
          params?.market_type === "OTC"
            ? [OTC_EUR]
            : [LIVE_EUR, LIVE_BTC, OTC_EUR];
        return { items, total: items.length, page: 1, page_size: 24, total_pages: 1 };
      });
    const searchSpy = vi
      .spyOn(marketService, "searchAssets")
      .mockResolvedValue({ items: [LIVE_BTC], total: 1, page: 1, page_size: 24, total_pages: 1 });

    renderWithRouter(
      <Routes>
        <Route path="/markets" element={<MarketsPage />} />
        <Route path="/trade" element={<div>Terminal View</div>} />
      </Routes>,
      ["/markets"]
    );

    expect(await screen.findByText("EUR/USD")).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Currencies \/ Forex/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Cryptocurrencies/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Commodities/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Stocks/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /Indices/i })).toBeInTheDocument();

    // Switch to OTC -> shows honest OTC unavailable banner and isolated catalog
    fireEvent.click(screen.getByRole("tab", { name: /^OTC$/i }));
    expect(
      await screen.findByText(/Authorized OTC Provider Unavailable/i)
    ).toBeInTheDocument();
    expect(listAssetsSpy).toHaveBeenCalledWith(
      expect.objectContaining({ market_type: "OTC" })
    );

    // Switch back to All Markets and search BTC
    fireEvent.click(screen.getByRole("tab", { name: /All Markets/i }));
    fireEvent.change(screen.getByLabelText(/Search assets/i), {
      target: { value: "BTC" },
    });
    await waitFor(() => {
      expect(searchSpy).toHaveBeenCalled();
    });

    // Open details drawer and jump to terminal
    const detailsBtn = await screen.findByLabelText(/View details for BTC\/USD/i);
    fireEvent.click(detailsBtn);
    expect(
      await screen.findByRole("dialog", { name: /Asset details for BTC\/USD/i })
    ).toBeInTheDocument();
    fireEvent.click(
      screen.getByRole("button", { name: /Open in Trading Terminal/i })
    );

    await waitFor(() => {
      expect(screen.getByText("Terminal View")).toBeInTheDocument();
      expect(useTerminalStore.getState().selectedAssetId).toBe(2);
      expect(useTerminalStore.getState().openAssetTabs[0].symbol).toBe("BTC/USD");
    });
  });

  it("supports separate LIVE/OTC Watchlist tabs and persisted reordering", async () => {
    const mockFavs: FavoriteAssetItem[] = [
      {
        asset_id: 1,
        market_type: "LIVE",
        sort_order: 0,
        created_at: "2026-12-08T10:00:00Z",
        asset: LIVE_EUR,
      },
      {
        asset_id: 2,
        market_type: "LIVE",
        sort_order: 1,
        created_at: "2026-12-08T10:01:00Z",
        asset: LIVE_BTC,
      },
    ];
    vi.spyOn(marketService, "listFavoriteDetails").mockResolvedValue(mockFavs);
    const reorderSpy = vi
      .spyOn(marketService, "reorderFavorites")
      .mockResolvedValue([mockFavs[1], mockFavs[0]]);

    renderWithRouter(<WatchlistPage />);

    expect(await screen.findByText("EUR/USD")).toBeInTheDocument();
    expect(screen.getByText("BTC/USD")).toBeInTheDocument();

    fireEvent.click(screen.getByLabelText(/Move BTC\/USD up/i));
    await waitFor(() => {
      expect(reorderSpy).toHaveBeenCalledWith([2, 1], undefined);
    });
  });

  it("manages independent multi-asset tabs and recently closed assets in TerminalHeader", () => {
    const store = useTerminalStore.getState();
    store.openAssetTab(LIVE_EUR);
    store.openAssetTab(LIVE_BTC);
    store.openAssetTab(OTC_EUR);

    renderWithRouter(
      <TerminalHeader
        selectedAsset={OTC_EUR}
        connectionStatus="connected"
        onOpenPairSelector={() => {}}
      />
    );

    expect(screen.getByRole("tab", { name: /EUR\/USD .* LIVE/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /BTC\/USD/i })).toBeInTheDocument();
    expect(screen.getByRole("tab", { name: /EUR\/USD-OTC/i })).toBeInTheDocument();

    // Switch tab to LIVE EUR/USD and close OTC tab
    fireEvent.click(screen.getByRole("tab", { name: /EUR\/USD .* LIVE/i }));
    expect(useTerminalStore.getState().selectedAssetId).toBe(1);

    fireEvent.click(screen.getByLabelText(/Close EUR\/USD-OTC tab/i));
    expect(useTerminalStore.getState().openAssetTabs).toHaveLength(2);
    expect(useTerminalStore.getState().recentAssets[0].symbol).toBe("EUR/USD-OTC");
  });
});
