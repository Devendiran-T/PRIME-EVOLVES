import { apiClient } from "./apiClient";
import type {
  Asset,
  AssetCategory,
  AssetListResponse,
  MarketType,
} from "../types/market";

export interface AssetQueryParams {
  category?: string;
  market_type?: MarketType;
  provider?: string;
  status?: string;
  search?: string;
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

export const marketService = {
  async listCategories(): Promise<AssetCategory[]> {
    const { data } = await apiClient.get<AssetCategory[]>("/markets/categories");
    return data;
  },

  async listAssets(params: AssetQueryParams = {}): Promise<AssetListResponse> {
    const { data } = await apiClient.get<AssetListResponse>("/markets/assets", {
      params,
    });
    return data;
  },

  async getAssetDetail(assetId: number): Promise<Asset> {
    const { data } = await apiClient.get<Asset>(`/markets/assets/${assetId}`);
    return data;
  },

  async getAssetQuote(
    assetId: number,
    marketType?: MarketType
  ): Promise<QuoteResponse> {
    const { data } = await apiClient.get<QuoteResponse>(
      `/markets/assets/${assetId}/quote`,
      { params: marketType ? { market_type: marketType } : undefined }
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

  async listFavorites(): Promise<number[]> {
    const { data } = await apiClient.get<number[]>("/markets/favorites");
    return data;
  },

  async addFavorite(assetId: number): Promise<number[]> {
    const { data } = await apiClient.post<number[]>(
      `/markets/favorites/${assetId}`
    );
    return data;
  },

  async removeFavorite(assetId: number): Promise<number[]> {
    const { data } = await apiClient.delete<number[]>(
      `/markets/favorites/${assetId}`
    );
    return data;
  },
};
