import { apiClient } from "./apiClient";
import type {
  Asset,
  AssetCategory,
  AssetListResponse,
  FavoriteAssetItem,
  MarketAvailabilityFilter,
  MarketFeedStatusSummary,
  MarketSortOption,
  MarketType,
} from "../types/market";

export interface AssetQueryParams {
  category?: string;
  market_type?: MarketType;
  provider?: string;
  status?: string;
  availability?: MarketAvailabilityFilter;
  favorites_only?: boolean;
  search?: string;
  sort_by?: MarketSortOption;
  page?: number;
  page_size?: number;
}

export interface QuoteResponse {
  asset_id: number;
  symbol: string;
  category: string;
  market_type: MarketType;
  provider: string | null;
  price: string | null;
  bid: string | null;
  ask: string | null;
  timestamp: string | null;
  status: string;
  is_stale: boolean;
  message?: string | null;
}

export interface CandleItem {
  asset_id: number;
  market_type: MarketType;
  timeframe: string;
  time: string;
  open: string;
  high: string;
  low: string;
  close: string;
  volume: string | null;
  provider: string;
}

export interface CandleListResponse {
  asset_id: number;
  symbol: string;
  market_type: MarketType;
  timeframe: string;
  provider: string | null;
  status: string;
  candles: CandleItem[];
}

export interface AssetStatusResponse {
  asset_id: number;
  symbol: string;
  market_type: MarketType;
  session_status: string;
  data_status: string;
  is_tradable: boolean;
  last_update_at: string | null;
}

export interface TimeframeOption {
  id: string;
  label: string;
  seconds: number;
  requires_subminute_feed: boolean;
  available: boolean;
}

export interface ServerChartPreferences {
  selected_asset_id: number | null;
  selected_market_type: MarketType | null;
  chart_type: string;
  timeframe: string;
  display_timezone: string;
  show_grid: boolean;
  show_crosshair: boolean;
  show_price_scale: boolean;
  show_time_scale: boolean;
  show_last_price_line: boolean;
  up_color: string;
  down_color: string;
  background_color: string;
}

const _inFlightControllers = new Map<string, AbortController>();

function nextAbortSignal(key: string): AbortSignal {
  const prev = _inFlightControllers.get(key);
  if (prev) prev.abort();
  const controller = new AbortController();
  _inFlightControllers.set(key, controller);
  return controller.signal;
}

export const marketService = {
  async listCategories(): Promise<AssetCategory[]> {
    const { data } = await apiClient.get<AssetCategory[]>("/markets/categories");
    return data;
  },

  async listAssets(params: AssetQueryParams = {}): Promise<AssetListResponse> {
    const { data } = await apiClient.get<AssetListResponse>("/markets/assets", {
      params,
      signal: nextAbortSignal("listAssets"),
    });
    return data;
  },

  async searchAssets(
    q: string,
    params: Omit<AssetQueryParams, "search"> = {}
  ): Promise<AssetListResponse> {
    const { data } = await apiClient.get<AssetListResponse>("/markets/search", {
      params: { q, ...params },
    });
    return data;
  },

  async getMarketFeedStatus(): Promise<MarketFeedStatusSummary> {
    const { data } = await apiClient.get<MarketFeedStatusSummary>("/markets/status");
    return data;
  },

  async getAssetDetail(assetId: number): Promise<Asset> {
    const { data } = await apiClient.get<Asset>(`/markets/assets/${assetId}`, {
      signal: nextAbortSignal("getAssetDetail"),
    });
    return data;
  },

  async getAssetQuote(
    assetId: number,
    marketType?: MarketType
  ): Promise<QuoteResponse> {
    const { data } = await apiClient.get<QuoteResponse>(
      `/markets/assets/${assetId}/quote`,
      {
        params: marketType ? { market_type: marketType } : undefined,
        signal: nextAbortSignal("getAssetQuote"),
      }
    );
    return data;
  },

  async getAssetCandles(
    assetId: number,
    timeframe: string,
    marketType?: MarketType,
    limit = 120
  ): Promise<CandleListResponse> {
    const { data } = await apiClient.get<CandleListResponse>(
      `/markets/assets/${assetId}/candles`,
      {
        params: {
          timeframe,
          limit,
          ...(marketType ? { market_type: marketType } : {}),
        },
        signal: nextAbortSignal("getAssetCandles"),
      }
    );
    return data;
  },

  async getAssetStatus(assetId: number): Promise<AssetStatusResponse> {
    const { data } = await apiClient.get<AssetStatusResponse>(
      `/markets/assets/${assetId}/status`
    );
    return data;
  },

  async listTimeframes(assetId?: number): Promise<TimeframeOption[]> {
    const { data } = await apiClient.get<TimeframeOption[]>(
      "/market-data/timeframes",
      { params: assetId ? { asset_id: assetId } : undefined }
    );
    return data;
  },

  async getChartPreferences(): Promise<ServerChartPreferences> {
    const { data } = await apiClient.get<ServerChartPreferences>(
      "/market-data/preferences"
    );
    return data;
  },

  async saveChartPreferences(
    patch: Partial<ServerChartPreferences>
  ): Promise<ServerChartPreferences> {
    const { data } = await apiClient.put<ServerChartPreferences>(
      "/market-data/preferences",
      patch
    );
    return data;
  },

  async listFavorites(marketType?: MarketType): Promise<number[]> {
    const { data } = await apiClient.get<number[]>("/markets/favorites", {
      params: marketType ? { market_type: marketType } : undefined,
    });
    return data;
  },

  async listFavoriteDetails(marketType?: MarketType): Promise<FavoriteAssetItem[]> {
    const { data } = await apiClient.get<FavoriteAssetItem[]>(
      "/markets/favorites/details",
      {
        params: marketType ? { market_type: marketType } : undefined,
      }
    );
    return data;
  },

  async addFavorite(assetId: number, marketType?: MarketType): Promise<number[]> {
    const { data } = await apiClient.post<number[]>(
      `/markets/favorites/${assetId}`,
      undefined,
      { params: marketType ? { market_type: marketType } : undefined }
    );
    return data;
  },

  async removeFavorite(assetId: number): Promise<number[]> {
    const { data } = await apiClient.delete<number[]>(
      `/markets/favorites/${assetId}`
    );
    return data;
  },

  async reorderFavorites(
    assetIds: number[],
    marketType?: MarketType
  ): Promise<FavoriteAssetItem[]> {
    const { data } = await apiClient.patch<FavoriteAssetItem[]>(
      "/markets/favorites/reorder",
      {
        asset_ids: assetIds,
        ...(marketType ? { market_type: marketType } : {}),
      }
    );
    return data;
  },
};
