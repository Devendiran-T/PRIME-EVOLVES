export type ChartType = "candlestick" | "line" | "area" | "bar" | "heikin_ashi";

export type MarketConnectionStatus =
  | "connected"
  | "connecting"
  | "disconnected"
  | "delayed"
  | "stale"
  | "unavailable";

export interface ChartAppearancePreferences {
  displayTimezone: string;
  showGrid: boolean;
  showPriceScale: boolean;
  showTimeScale: boolean;
  showLastPriceLine: boolean;
  upColor: string;
  downColor: string;
  backgroundColor: string;
}

export type MarketFilterType = "ALL" | "LIVE" | "OTC";

export type TradeDirection = "CALL" | "PUT";

export type TradeSubmissionState =
  | "idle"
  | "validating"
  | "confirmation_required"
  | "submitting"
  | "accepted"
  | "rejected"
  | "error";

export type BottomPanelTab =
  | "open_trades"
  | "trade_history"
  | "results"
  | "account_activity"
  | "market_info";

export type IndicatorCategory =
  | "Trend"
  | "Momentum"
  | "Volatility"
  | "Volume"
  | "Trend Strength"
  | "Other";

export interface IndicatorDefinition {
  id: string;
  name: string;
  shortName: string;
  category: IndicatorCategory;
  description: string;
}

export interface DrawingToolDefinition {
  id: string;
  label: string;
  group: "navigation" | "lines" | "fibonacci" | "shapes" | "annotations";
}
