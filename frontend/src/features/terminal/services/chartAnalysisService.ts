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
};
