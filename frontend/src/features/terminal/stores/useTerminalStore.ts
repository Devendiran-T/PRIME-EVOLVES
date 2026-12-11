import { create } from "zustand";
import type { Asset, MarketType } from "../../../types/market";
import type {
  BottomPanelTab,
  ChartAppearancePreferences,
  ChartType,
  MarketFilterType,
  TradeDirection,
  TradeSubmissionState,
} from "../types/terminal";

const CHART_PREFS_STORAGE_KEY = "pe_chart_prefs";

const DEFAULT_CHART_PREFS: ChartAppearancePreferences = {
  displayTimezone: "Asia/Kolkata",
  showGrid: true,
  showPriceScale: true,
  showTimeScale: true,
  showLastPriceLine: true,
  upColor: "#20C997",
  downColor: "#F05D5E",
  backgroundColor: "#050505",
};

function loadStoredChartState(): {
  chartType: ChartType;
  timeframe: string;
  crosshairEnabled: boolean;
  chartPreferences: ChartAppearancePreferences;
} {
  if (typeof window === "undefined") {
    return {
      chartType: "candlestick",
      timeframe: "1m",
      crosshairEnabled: true,
      chartPreferences: DEFAULT_CHART_PREFS,
    };
  }
  try {
    const raw = localStorage.getItem(CHART_PREFS_STORAGE_KEY);
    if (!raw) {
      return {
        chartType: "candlestick",
        timeframe: "1m",
        crosshairEnabled: true,
        chartPreferences: DEFAULT_CHART_PREFS,
      };
    }
    const parsed = JSON.parse(raw);
    return {
      chartType: parsed.chartType ?? "candlestick",
      timeframe: parsed.timeframe ?? "1m",
      crosshairEnabled: parsed.crosshairEnabled ?? true,
      chartPreferences: { ...DEFAULT_CHART_PREFS, ...(parsed.chartPreferences ?? {}) },
    };
  } catch {
    return {
      chartType: "candlestick",
      timeframe: "1m",
      crosshairEnabled: true,
      chartPreferences: DEFAULT_CHART_PREFS,
    };
  }
}

function saveStoredChartState(state: {
  chartType: ChartType;
  timeframe: string;
  crosshairEnabled: boolean;
  chartPreferences: ChartAppearancePreferences;
}) {
  if (typeof window === "undefined") return;
  try {
    localStorage.setItem(CHART_PREFS_STORAGE_KEY, JSON.stringify(state));
  } catch {
    // ignore storage quota errors
  }
}

const initialChart = loadStoredChartState();

export interface TerminalAssetTab {
  assetId: number;
  symbol: string;
  displayName: string;
  marketType: MarketType;
  categoryCode: string | null;
  payoutPercentage: string | null;
  timeframe: string;
}

export interface TerminalNotification {
  id: string;
  title: string;
  message: string;
  tone: "success" | "danger" | "neutral" | "gold";
  timestamp: string;
  read: boolean;
}

interface TerminalUIState {
  // Asset navigation & multi-asset tabs
  selectedAssetId: number | null;
  openAssetTabs: TerminalAssetTab[];
  recentAssets: TerminalAssetTab[];
  searchQuery: string;
  selectedCategoryCode: string; // "ALL" | "FAVORITES" | category code
  marketFilter: MarketFilterType;
  assetSidebarCollapsed: boolean;
  mobileAssetDrawerOpen: boolean;

  // Chart preferences
  chartType: ChartType;
  timeframe: string;
  zoomLevel: number;
  chartResetNonce: number;
  crosshairEnabled: boolean;
  chartPreferences: ChartAppearancePreferences;
  isFullscreen: boolean;
  indicatorPanelOpen: boolean;
  drawingToolbarOpen: boolean;
  chartSettingsOpen: boolean;
  selectedIndicatorIds: string[];
  activeDrawingTool: string;

  // Trading control panel
  panelAccountMode: "DEMO" | "REAL";
  expirySeconds: number;
  expiryMode: "duration" | "clock";
  tradeAmount: string;
  investmentMode: "amount" | "percentage";
  confirmBeforeTrade: boolean;
  pendingDirection: TradeDirection | null;
  tradeState: TradeSubmissionState;
  tradeFeedback: string | null;
  mobileTradeSheetOpen: boolean;
  tabletTradePanelCollapsed: boolean;

  // Bottom panel
  bottomTab: BottomPanelTab;
  bottomExpanded: boolean;

  // Notifications
  notifications: TerminalNotification[];

  // Actions
  setSelectedAssetId: (id: number | null) => void;
  openAssetTab: (asset: Asset) => void;
  switchAssetTab: (assetId: number) => void;
  closeAssetTab: (assetId: number) => void;
  reopenRecentAsset: (assetId: number) => void;
  setSearchQuery: (q: string) => void;
  setSelectedCategoryCode: (code: string) => void;
  setMarketFilter: (filter: MarketFilterType) => void;
  setAssetSidebarCollapsed: (collapsed: boolean) => void;
  setMobileAssetDrawerOpen: (open: boolean) => void;

  setChartType: (type: ChartType) => void;
  setTimeframe: (tf: string) => void;
  updateChartPreferences: (patch: Partial<ChartAppearancePreferences>) => void;
  hydrateChartPreferences: (prefs: Partial<ChartAppearancePreferences> & {
    chartType?: ChartType;
    timeframe?: string;
    crosshairEnabled?: boolean;
  }) => void;
  zoomIn: () => void;
  zoomOut: () => void;
  resetZoom: () => void;
  toggleCrosshair: () => void;
  setFullscreen: (fs: boolean) => void;
  setIndicatorPanelOpen: (open: boolean) => void;
  setDrawingToolbarOpen: (open: boolean) => void;
  setChartSettingsOpen: (open: boolean) => void;
  addIndicator: (id: string) => void;
  removeIndicator: (id: string) => void;
  setActiveDrawingTool: (toolId: string) => void;

  setPanelAccountMode: (mode: "DEMO" | "REAL") => void;
  setExpirySeconds: (sec: number) => void;
  setExpiryMode: (mode: "duration" | "clock") => void;
  setTradeAmount: (amount: string) => void;
  setInvestmentMode: (mode: "amount" | "percentage") => void;
  setConfirmBeforeTrade: (confirm: boolean) => void;
  setTradeInteraction: (
    state: TradeSubmissionState,
    feedback?: string | null,
    direction?: TradeDirection | null
  ) => void;
  setMobileTradeSheetOpen: (open: boolean) => void;
  setTabletTradePanelCollapsed: (collapsed: boolean) => void;

  setBottomTab: (tab: BottomPanelTab) => void;
  setBottomExpanded: (expanded: boolean) => void;
  addNotification: (item: Omit<TerminalNotification, "id" | "timestamp" | "read">) => void;
  markAllNotificationsRead: () => void;
}

export const useTerminalStore = create<TerminalUIState>((set) => ({
  selectedAssetId: null,
  openAssetTabs: [],
  recentAssets: [],
  searchQuery: "",
  selectedCategoryCode: "ALL",
  marketFilter: "ALL",
  assetSidebarCollapsed: true,
  mobileAssetDrawerOpen: false,

  chartType: initialChart.chartType,
  timeframe: initialChart.timeframe,
  zoomLevel: 100,
  chartResetNonce: 0,
  crosshairEnabled: initialChart.crosshairEnabled,
  chartPreferences: initialChart.chartPreferences,
  isFullscreen: false,
  indicatorPanelOpen: false,
  drawingToolbarOpen: false,
  chartSettingsOpen: false,
  selectedIndicatorIds: [],
  activeDrawingTool: "cursor",

  panelAccountMode: "DEMO",
  expirySeconds: 60,
  expiryMode: "duration",
  tradeAmount: "1",
  investmentMode: "amount" as "amount" | "percentage",
  confirmBeforeTrade: false,
  pendingDirection: null,
  tradeState: "idle",
  tradeFeedback: null,
  mobileTradeSheetOpen: false,
  tabletTradePanelCollapsed: false,

  bottomTab: "open_trades",
  bottomExpanded: false,
  notifications: [],

  setSelectedAssetId: (selectedAssetId) => set({ selectedAssetId }),
  openAssetTab: (asset) =>
    set((s) => {
      const existing = s.openAssetTabs.find(
        (t) => t.assetId === asset.id && t.marketType === asset.market_type
      );
      const nextTimeframe =
        existing?.timeframe ??
        (asset.supported_timeframes?.length ? asset.supported_timeframes[0] : s.timeframe);
      const nextExpiry =
        asset.supported_expiry_options?.length
          ? asset.supported_expiry_options.includes(s.expirySeconds)
            ? s.expirySeconds
            : asset.supported_expiry_options[0]
          : s.expirySeconds;

      const updatedTabs = existing
        ? s.openAssetTabs.map((t) =>
            t.assetId === asset.id && t.marketType === asset.market_type
              ? {
                  ...t,
                  symbol: asset.symbol,
                  displayName: asset.display_name,
                  payoutPercentage: asset.payout_percentage,
                }
              : t
          )
        : [
            ...s.openAssetTabs,
            {
              assetId: asset.id,
              symbol: asset.symbol,
              displayName: asset.display_name,
              marketType: asset.market_type,
              categoryCode: asset.category_code,
              payoutPercentage: asset.payout_percentage,
              timeframe: nextTimeframe,
            },
          ];

      return {
        selectedAssetId: asset.id,
        openAssetTabs: updatedTabs,
        recentAssets: s.recentAssets.filter((r) => r.assetId !== asset.id),
        timeframe: nextTimeframe,
        expirySeconds: nextExpiry,
        tradeState: "idle",
        tradeFeedback: null,
        pendingDirection: null,
      };
    }),
  switchAssetTab: (assetId) =>
    set((s) => {
      const tab = s.openAssetTabs.find((t) => t.assetId === assetId);
      if (!tab) return { selectedAssetId: assetId };
      return {
        selectedAssetId: tab.assetId,
        timeframe: tab.timeframe,
        tradeState: "idle",
        tradeFeedback: null,
        pendingDirection: null,
      };
    }),
  closeAssetTab: (assetId) =>
    set((s) => {
      const idx = s.openAssetTabs.findIndex((t) => t.assetId === assetId);
      if (idx === -1) return s;
      const closed = s.openAssetTabs[idx];
      const remaining = s.openAssetTabs.filter((t) => t.assetId !== assetId);
      const nextRecent = [closed, ...s.recentAssets.filter((r) => r.assetId !== closed.assetId)].slice(
        0,
        8
      );
      if (s.selectedAssetId !== assetId) {
        return { openAssetTabs: remaining, recentAssets: nextRecent };
      }
      const nextActive = remaining[idx] ?? remaining[idx - 1] ?? null;
      return {
        openAssetTabs: remaining,
        recentAssets: nextRecent,
        selectedAssetId: nextActive ? nextActive.assetId : null,
        timeframe: nextActive ? nextActive.timeframe : s.timeframe,
      };
    }),
  reopenRecentAsset: (assetId) =>
    set((s) => {
      const recent = s.recentAssets.find((r) => r.assetId === assetId);
      if (!recent) return s;
      const alreadyOpen = s.openAssetTabs.some((t) => t.assetId === assetId);
      return {
        selectedAssetId: recent.assetId,
        timeframe: recent.timeframe,
        openAssetTabs: alreadyOpen ? s.openAssetTabs : [...s.openAssetTabs, recent],
        recentAssets: s.recentAssets.filter((r) => r.assetId !== assetId),
      };
    }),
  setSearchQuery: (searchQuery) => set({ searchQuery }),
  setSelectedCategoryCode: (selectedCategoryCode) => set({ selectedCategoryCode }),
  setMarketFilter: (marketFilter) => set({ marketFilter }),
  setAssetSidebarCollapsed: (assetSidebarCollapsed) => set({ assetSidebarCollapsed }),
  setMobileAssetDrawerOpen: (mobileAssetDrawerOpen) => set({ mobileAssetDrawerOpen }),

  setChartType: (chartType) =>
    set((s) => {
      saveStoredChartState({
        chartType,
        timeframe: s.timeframe,
        crosshairEnabled: s.crosshairEnabled,
        chartPreferences: s.chartPreferences,
      });
      return { chartType };
    }),
  setTimeframe: (timeframe) =>
    set((s) => {
      saveStoredChartState({
        chartType: s.chartType,
        timeframe,
        crosshairEnabled: s.crosshairEnabled,
        chartPreferences: s.chartPreferences,
      });
      return {
        timeframe,
        openAssetTabs: s.openAssetTabs.map((tab) =>
          tab.assetId === s.selectedAssetId ? { ...tab, timeframe } : tab
        ),
      };
    }),
  updateChartPreferences: (patch) =>
    set((s) => {
      const next = { ...s.chartPreferences, ...patch };
      saveStoredChartState({
        chartType: s.chartType,
        timeframe: s.timeframe,
        crosshairEnabled: s.crosshairEnabled,
        chartPreferences: next,
      });
      return { chartPreferences: next };
    }),
  hydrateChartPreferences: (prefs) =>
    set((s) => {
      const nextPrefs: ChartAppearancePreferences = {
        ...s.chartPreferences,
        ...(prefs.displayTimezone !== undefined ? { displayTimezone: prefs.displayTimezone } : {}),
        ...(prefs.showGrid !== undefined ? { showGrid: prefs.showGrid } : {}),
        ...(prefs.showPriceScale !== undefined ? { showPriceScale: prefs.showPriceScale } : {}),
        ...(prefs.showTimeScale !== undefined ? { showTimeScale: prefs.showTimeScale } : {}),
        ...(prefs.showLastPriceLine !== undefined
          ? { showLastPriceLine: prefs.showLastPriceLine }
          : {}),
        ...(prefs.upColor !== undefined ? { upColor: prefs.upColor } : {}),
        ...(prefs.downColor !== undefined ? { downColor: prefs.downColor } : {}),
        ...(prefs.backgroundColor !== undefined ? { backgroundColor: prefs.backgroundColor } : {}),
      };
      const nextChartType = prefs.chartType ?? s.chartType;
      const nextCrosshair = prefs.crosshairEnabled ?? s.crosshairEnabled;
      saveStoredChartState({
        chartType: nextChartType,
        timeframe: s.timeframe,
        crosshairEnabled: nextCrosshair,
        chartPreferences: nextPrefs,
      });
      return {
        chartType: nextChartType,
        crosshairEnabled: nextCrosshair,
        chartPreferences: nextPrefs,
      };
    }),
  zoomIn: () => set((s) => ({ zoomLevel: Math.min(200, s.zoomLevel + 15) })),
  zoomOut: () => set((s) => ({ zoomLevel: Math.max(50, s.zoomLevel - 15) })),
  resetZoom: () => set((s) => ({ zoomLevel: 100, chartResetNonce: s.chartResetNonce + 1 })),
  toggleCrosshair: () =>
    set((s) => {
      const crosshairEnabled = !s.crosshairEnabled;
      saveStoredChartState({
        chartType: s.chartType,
        timeframe: s.timeframe,
        crosshairEnabled,
        chartPreferences: s.chartPreferences,
      });
      return { crosshairEnabled };
    }),
  setFullscreen: (isFullscreen) => set({ isFullscreen }),
  setIndicatorPanelOpen: (indicatorPanelOpen) => set({ indicatorPanelOpen }),
  setDrawingToolbarOpen: (drawingToolbarOpen) => set({ drawingToolbarOpen }),
  setChartSettingsOpen: (chartSettingsOpen) => set({ chartSettingsOpen }),
  addIndicator: (id) =>
    set((s) => ({
      selectedIndicatorIds: s.selectedIndicatorIds.includes(id)
        ? s.selectedIndicatorIds
        : [...s.selectedIndicatorIds, id],
    })),
  removeIndicator: (id) =>
    set((s) => ({
      selectedIndicatorIds: s.selectedIndicatorIds.filter((item) => item !== id),
    })),
  setActiveDrawingTool: (activeDrawingTool) => set({ activeDrawingTool }),

  setPanelAccountMode: (panelAccountMode) => set({ panelAccountMode }),
  setExpirySeconds: (expirySeconds) => set({ expirySeconds }),
  setExpiryMode: (expiryMode) => set({ expiryMode }),
  setTradeAmount: (tradeAmount) => set({ tradeAmount }),
  setInvestmentMode: (investmentMode) => set({ investmentMode }),
  setConfirmBeforeTrade: (confirmBeforeTrade) => set({ confirmBeforeTrade }),
  setTradeInteraction: (tradeState, tradeFeedback = null, pendingDirection = null) =>
    set({ tradeState, tradeFeedback, pendingDirection }),
  setMobileTradeSheetOpen: (mobileTradeSheetOpen) => set({ mobileTradeSheetOpen }),
  setTabletTradePanelCollapsed: (tabletTradePanelCollapsed) => set({ tabletTradePanelCollapsed }),

  setBottomTab: (bottomTab) => set({ bottomTab, bottomExpanded: true }),
  setBottomExpanded: (bottomExpanded) => set({ bottomExpanded }),
  addNotification: (item) =>
    set((s) => ({
      notifications: [
        {
          ...item,
          id: `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
          timestamp: new Date().toISOString(),
          read: false,
        },
        ...s.notifications,
      ].slice(0, 25),
    })),
  markAllNotificationsRead: () =>
    set((s) => ({
      notifications: s.notifications.map((n) => ({ ...n, read: true })),
    })),
}));
