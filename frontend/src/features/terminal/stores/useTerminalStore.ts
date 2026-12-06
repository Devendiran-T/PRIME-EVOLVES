import { create } from "zustand";
import type {
  BottomPanelTab,
  ChartType,
  MarketFilterType,
  TradeDirection,
  TradeSubmissionState,
} from "../types/terminal";

export interface TerminalNotification {
  id: string;
  title: string;
  message: string;
  tone: "success" | "danger" | "neutral" | "gold";
  timestamp: string;
  read: boolean;
}

interface TerminalUIState {
  // Asset navigation
  selectedAssetId: number | null;
  searchQuery: string;
  selectedCategoryCode: string; // "ALL" | "FAVORITES" | category code
  marketFilter: MarketFilterType;
  assetSidebarCollapsed: boolean;
  mobileAssetDrawerOpen: boolean;

  // Chart preferences
  chartType: ChartType;
  timeframe: string;
  zoomLevel: number;
  crosshairEnabled: boolean;
  isFullscreen: boolean;
  indicatorPanelOpen: boolean;
  drawingToolbarOpen: boolean;
  chartSettingsOpen: boolean;
  selectedIndicatorIds: string[];
  activeDrawingTool: string;

  // Trading control panel
  expirySeconds: number;
  tradeAmount: string;
  confirmBeforeTrade: boolean;
  pendingDirection: TradeDirection | null;
  tradeState: TradeSubmissionState;
  tradeFeedback: string | null;
  mobileTradeSheetOpen: boolean;

  // Bottom panel
  bottomTab: BottomPanelTab;
  bottomExpanded: boolean;

  // Notifications
  notifications: TerminalNotification[];

  // Actions
  setSelectedAssetId: (id: number | null) => void;
  setSearchQuery: (q: string) => void;
  setSelectedCategoryCode: (code: string) => void;
  setMarketFilter: (filter: MarketFilterType) => void;
  setAssetSidebarCollapsed: (collapsed: boolean) => void;
  setMobileAssetDrawerOpen: (open: boolean) => void;

  setChartType: (type: ChartType) => void;
  setTimeframe: (tf: string) => void;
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

  setExpirySeconds: (sec: number) => void;
  setTradeAmount: (amount: string) => void;
  setConfirmBeforeTrade: (confirm: boolean) => void;
  setTradeInteraction: (
    state: TradeSubmissionState,
    feedback?: string | null,
    direction?: TradeDirection | null
  ) => void;
  setMobileTradeSheetOpen: (open: boolean) => void;

  setBottomTab: (tab: BottomPanelTab) => void;
  setBottomExpanded: (expanded: boolean) => void;
  addNotification: (item: Omit<TerminalNotification, "id" | "timestamp" | "read">) => void;
  markAllNotificationsRead: () => void;
}

export const useTerminalStore = create<TerminalUIState>((set) => ({
  selectedAssetId: null,
  searchQuery: "",
  selectedCategoryCode: "ALL",
  marketFilter: "ALL",
  assetSidebarCollapsed: false,
  mobileAssetDrawerOpen: false,

  chartType: "candlestick",
  timeframe: "1m",
  zoomLevel: 100,
  crosshairEnabled: true,
  isFullscreen: false,
  indicatorPanelOpen: false,
  drawingToolbarOpen: true,
  chartSettingsOpen: false,
  selectedIndicatorIds: [],
  activeDrawingTool: "cursor",

  expirySeconds: 60,
  tradeAmount: "10",
  confirmBeforeTrade: false,
  pendingDirection: null,
  tradeState: "idle",
  tradeFeedback: null,
  mobileTradeSheetOpen: false,

  bottomTab: "open_trades",
  bottomExpanded: true,
  notifications: [],

  setSelectedAssetId: (selectedAssetId) => set({ selectedAssetId }),
  setSearchQuery: (searchQuery) => set({ searchQuery }),
  setSelectedCategoryCode: (selectedCategoryCode) => set({ selectedCategoryCode }),
  setMarketFilter: (marketFilter) => set({ marketFilter }),
  setAssetSidebarCollapsed: (assetSidebarCollapsed) => set({ assetSidebarCollapsed }),
  setMobileAssetDrawerOpen: (mobileAssetDrawerOpen) => set({ mobileAssetDrawerOpen }),

  setChartType: (chartType) => set({ chartType }),
  setTimeframe: (timeframe) => set({ timeframe }),
  zoomIn: () => set((s) => ({ zoomLevel: Math.min(200, s.zoomLevel + 15) })),
  zoomOut: () => set((s) => ({ zoomLevel: Math.max(50, s.zoomLevel - 15) })),
  resetZoom: () => set({ zoomLevel: 100 }),
  toggleCrosshair: () => set((s) => ({ crosshairEnabled: !s.crosshairEnabled })),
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

  setExpirySeconds: (expirySeconds) => set({ expirySeconds }),
  setTradeAmount: (tradeAmount) => set({ tradeAmount }),
  setConfirmBeforeTrade: (confirmBeforeTrade) => set({ confirmBeforeTrade }),
  setTradeInteraction: (tradeState, tradeFeedback = null, pendingDirection = null) =>
    set({ tradeState, tradeFeedback, pendingDirection }),
  setMobileTradeSheetOpen: (mobileTradeSheetOpen) => set({ mobileTradeSheetOpen }),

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
