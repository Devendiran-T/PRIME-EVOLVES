import { apiClient } from "./apiClient";

export interface TradeRecord {
  id: number;
  public_trade_id: string;
  user_id: number;
  account_id: number;
  asset_id: number;
  asset_symbol: string | null;
  asset_category: string | null;
  provider_id: number;
  account_type: string;
  market_type: "LIVE" | "OTC";
  direction: "CALL" | "PUT";
  amount: string;
  currency: string;
  payout_percentage: string;
  entry_price: string;
  entry_timestamp: string;
  expiry_duration: number;
  expiry_timestamp: string;
  settlement_price: string | null;
  settlement_timestamp: string | null;
  profit_loss: string | null;
  total_return: string | null;
  status: string;
  result: string | null;
  created_at: string;
  updated_at: string;
}

export interface TradeListResponse {
  items: TradeRecord[];
  total: number;
}

export interface PlaceTradePayload {
  account_id: number;
  asset_id: number;
  market_type: "LIVE" | "OTC";
  direction: "CALL" | "PUT";
  amount: string;
  expiry_seconds: number;
  idempotency_key: string;
}

export const tradeService = {
  async placeTrade(payload: PlaceTradePayload): Promise<TradeRecord> {
    const { data } = await apiClient.post<TradeRecord>("/trades", payload);
    return data;
  },

  async listOpenTrades(): Promise<TradeListResponse> {
    const { data } = await apiClient.get<TradeListResponse>("/trades/open");
    return data;
  },

  async listTradeHistory(): Promise<TradeListResponse> {
    const { data } = await apiClient.get<TradeListResponse>("/trades/history");
    return data;
  },
};
