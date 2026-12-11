import { apiClient } from "../../../services/apiClient";
import type { MarketType } from "../../../types/market";
import type { IndicatorSettings } from "../utils/indicatorEngine";

export interface SavedIndicatorConfig {
  id: number;
  user_id: number;
  asset_id: number;
  market_type: MarketType;
  timeframe: string;
  indicator_name: string;
  configuration_json: IndicatorSettings;
  visibility: boolean;
}

export interface ChartDrawingData {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
  points?: { x: number; y: number }[];
  channelOffsetY?: number;
  color: string;
  lineWidth: number;
  lineStyle: "solid" | "dashed" | "dotted";
  fillOpacity?: number;
  text?: string;
  fibLevels?: number[];
  locked?: boolean;
  hidden?: boolean;
}

export interface SavedChartLayout {
  id: number;
  user_id: number;
  layout_name: string;
  asset_id: number;
  market_type: MarketType;
  timeframe: string;
  layout_config_json: {
    indicators?: {
      indicator_name: string;
      configuration_json: IndicatorSettings;
      visibility: boolean;
    }[];
    drawings?: {
      drawing_type: string;
      drawing_data_json: ChartDrawingData;
    }[];
    chart_type?: string;
    display_settings?: Record<string, unknown>;
  };
  is_default: boolean;
  created_at: string;
  updated_at: string;
}

export interface SavedChartDrawing {
  id: number;
  user_id: number;
  asset_id: number;
  market_type: MarketType;
  timeframe: string;
  drawing_type: string;
  drawing_data_json: ChartDrawingData;
}

export interface SavedChartTemplate {
  id: number;
  user_id: number;
  template_name: string;
  configuration_json: {
    indicators: {
      indicator_name: string;
      configuration_json: IndicatorSettings;
      visibility: boolean;
    }[];
    chart_type?: string;
  };
  is_default: boolean;
}

export const chartAnalysisService = {
  async listIndicatorConfigs(
    assetId: number,
    marketType: MarketType,
    timeframe: string
  ): Promise<SavedIndicatorConfig[]> {
    const { data } = await apiClient.get<SavedIndicatorConfig[]>(
      "/indicators/configurations",
      { params: { asset_id: assetId, market_type: marketType, timeframe } }
    );
    return data;
  },

  async saveIndicatorConfig(payload: {
    asset_id: number;
    market_type: MarketType;
    timeframe: string;
    indicator_name: string;
    configuration_json: IndicatorSettings;
    visibility: boolean;
  }): Promise<SavedIndicatorConfig> {
    const { data } = await apiClient.post<SavedIndicatorConfig>(
      "/indicators/configurations",
      payload
    );
    return data;
  },

  async updateIndicatorConfig(
    id: number,
    payload: { configuration_json?: IndicatorSettings; visibility?: boolean }
  ): Promise<SavedIndicatorConfig> {
    const { data } = await apiClient.put<SavedIndicatorConfig>(
      `/indicators/configurations/${id}`,
      payload
    );
    return data;
  },

  async deleteIndicatorConfig(id: number): Promise<void> {
    await apiClient.delete(`/indicators/configurations/${id}`);
  },

  async listDrawings(
    assetId: number,
    marketType: MarketType,
    timeframe: string
  ): Promise<SavedChartDrawing[]> {
    const { data } = await apiClient.get<SavedChartDrawing[]>("/chart/drawings", {
      params: { asset_id: assetId, market_type: marketType, timeframe },
    });
    return data;
  },

  async createDrawing(payload: {
    asset_id: number;
    market_type: MarketType;
    timeframe: string;
    drawing_type: string;
    drawing_data_json: ChartDrawingData;
  }): Promise<SavedChartDrawing> {
    const { data } = await apiClient.post<SavedChartDrawing>(
      "/chart/drawings",
      payload
    );
    return data;
  },

  async updateDrawing(
    id: number,
    drawing_data_json: ChartDrawingData
  ): Promise<SavedChartDrawing> {
    const { data } = await apiClient.put<SavedChartDrawing>(
      `/chart/drawings/${id}`,
      { drawing_data_json }
    );
    return data;
  },

  async deleteDrawing(id: number): Promise<void> {
    await apiClient.delete(`/chart/drawings/${id}`);
  },

  async clearDrawings(
    assetId: number,
    marketType: MarketType,
    timeframe: string
  ): Promise<void> {
    await apiClient.delete("/chart/drawings", {
      params: { asset_id: assetId, market_type: marketType, timeframe },
    });
  },

  async listTemplates(): Promise<SavedChartTemplate[]> {
    const { data } = await apiClient.get<SavedChartTemplate[]>("/chart/templates");
    return data;
  },

  async createTemplate(payload: {
    template_name: string;
    configuration_json: SavedChartTemplate["configuration_json"];
    is_default?: boolean;
  }): Promise<SavedChartTemplate> {
    const { data } = await apiClient.post<SavedChartTemplate>(
      "/chart/templates",
      payload
    );
    return data;
  },

  async deleteTemplate(id: number): Promise<void> {
    await apiClient.delete(`/chart/templates/${id}`);
  },

  async applyTemplate(
    id: number,
    payload: { asset_id: number; market_type: MarketType; timeframe: string }
  ): Promise<SavedIndicatorConfig[]> {
    const { data } = await apiClient.post<SavedIndicatorConfig[]>(
      `/chart/templates/${id}/apply`,
      payload
    );
    return data;
  },

  async listLayouts(
    assetId?: number,
    marketType?: MarketType
  ): Promise<SavedChartLayout[]> {
    const { data } = await apiClient.get<SavedChartLayout[]>("/chart/layouts", {
      params: {
        ...(assetId ? { asset_id: assetId } : {}),
        ...(marketType ? { market_type: marketType } : {}),
      },
    });
    return data;
  },

  async createLayout(payload: {
    layout_name: string;
    asset_id: number;
    market_type: MarketType;
    timeframe: string;
    layout_config_json: SavedChartLayout["layout_config_json"];
    is_default?: boolean;
  }): Promise<SavedChartLayout> {
    const { data } = await apiClient.post<SavedChartLayout>(
      "/chart/layouts",
      payload
    );
    return data;
  },

  async updateLayout(
    id: number,
    payload: {
      layout_name?: string;
      timeframe?: string;
      layout_config_json?: SavedChartLayout["layout_config_json"];
      is_default?: boolean;
    }
  ): Promise<SavedChartLayout> {
    const { data } = await apiClient.put<SavedChartLayout>(
      `/chart/layouts/${id}`,
      payload
    );
    return data;
  },

  async duplicateLayout(id: number): Promise<SavedChartLayout> {
    const { data } = await apiClient.post<SavedChartLayout>(
      `/chart/layouts/${id}/duplicate`
    );
    return data;
  },

  async deleteLayout(id: number): Promise<void> {
    await apiClient.delete(`/chart/layouts/${id}`);
  },

  async getMarketIntelligence(
    assetId: number,
    marketType: MarketType,
    timeframe: string,
    limit = 120
  ): Promise<MarketIntelligenceResponse> {
    const { data } = await apiClient.get<MarketIntelligenceResponse>(
      `/chart/analysis/${assetId}`,
      { params: { market_type: marketType, timeframe, limit } }
    );
    return data;
  },

  async scanMarkets(params: {
    timeframe?: string;
    category?: string;
    market_type?: string;
    limit_assets?: number;
  }): Promise<MarketScannerResponse> {
    const { data } = await apiClient.get<MarketScannerResponse>("/chart/scanner", {
      params,
    });
    return data;
  },
};

export interface MarketScannerItem {
  asset_id: number;
  symbol: string;
  display_name: string;
  category_code: string;
  market_type: "LIVE" | "OTC";
  timeframe: string;
  major_trend: string;
  minor_trend: string;
  structure: string;
  smc_events_count: number;
  ict_summary: string;
  volatility: string;
  market_condition: string;
  confluence: string;
  confluence_reasons: string[];
  explanation: string;
  is_stale: boolean;
  analyzed_at: string;
}

export interface MarketScannerResponse {
  total_assets: number;
  analyzed_count: number;
  bullish_count: number;
  bearish_count: number;
  sideways_count: number;
  high_volatility_count: number;
  recent_events_count: number;
  timeframe: string;
  scanned_at: string;
  items: MarketScannerItem[];
}

export interface MarketIntelligenceResponse {
  symbol: string;
  market_type: "LIVE" | "OTC";
  timeframe: string;
  htf_timeframe: string;
  candle_count: number;
  volume_available: boolean;
  is_stale: boolean;
  analyzed_at: string;
  confidence: "HIGH" | "MEDIUM" | "LOW";
  missing_data: string[];
  conflicting_signals: string[];
  major_trend: {
    classification: string;
    bias: string;
    strength: number;
    hh_count: number;
    hl_count: number;
    lh_count: number;
    ll_count: number;
    evidence: string[];
  };
  minor_trend: {
    classification: string;
    bias: string;
    strength: number;
    evidence: string[];
  };
  market_condition: {
    condition: string;
    evidence: string[];
  };
  volatility: {
    classification: string;
    atr: number;
    atr_pct: number;
    trend: string;
    percentile?: number;
    avg_body: number;
    wick_to_body_ratio: number;
  };
  smc: {
    structure_events: Array<{
      type: string;
      bias: string;
      price_level: number;
      timestamp: string;
      timeframe: string;
      confirmation_status: string;
      explanation: string;
    }>;
    equal_highs: Array<{ price: number; timestamp: string }>;
    equal_lows: Array<{ price: number; timestamp: string }>;
    liquidity_sweeps: Array<{
      type: string;
      price_level: number;
      timestamp: string;
      explanation: string;
    }>;
    latest_bias: string;
  };
  ict: {
    fair_value_gaps: Array<{
      type: string;
      low: number;
      high: number;
      timestamp: string;
      mitigation_status: string;
    }>;
    order_blocks: Array<{
      type: string;
      low: number;
      high: number;
      timestamp: string;
      invalidation: number;
      status: string;
    }>;
    premium_discount: {
      range_low: number;
      range_high: number;
      equilibrium: number;
      current_zone: string;
      ote_bullish_zone: [number, number];
      ote_bearish_zone: [number, number];
    } | null;
  };
  support_resistance: Array<{
    zone_type: string;
    low: number;
    high: number;
    mid: number;
    timeframe: string;
    reactions: number;
    strength: string;
    price_relation: string;
  }>;
  multi_timeframe: Array<{
    timeframe: string;
    classification: string;
    bias: string;
    candle_count: number;
  }>;
  explanation: {
    market_overview: string;
    major_trend: string;
    minor_trend: string;
    market_structure: string;
    smc_analysis: string;
    ict_analysis: string;
    volatility: string;
    market_condition: string;
    overall_bias: string;
    why: string;
    risk_observations: string;
  };
}
