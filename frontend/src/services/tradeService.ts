import { apiClient } from "./apiClient";
import type { TradingAccount } from "../types/auth";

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
  asset_name?: string | null;
  server_time?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TradeListResponse {
  items: TradeRecord[];
  total: number;
  limit?: number;
  offset?: number;
}

export interface DemoAccountDetail {
  account_id: number;
  account_number: string;
  account_type: "DEMO";
  currency: string;
  status: string;
  available_balance: string;
  reserved_balance: string;
  total_balance: string;
  open_trade_count: number;
  completed_trade_count: number;
  real_trading_enabled: boolean;
  created_at: string;
}

export interface DemoLedgerEntry {
  id: number;
  user_id: number;
  account_id: number;
  trade_id: number | null;
  transaction_type: string;
  display_type: string;
  amount: string;
  balance_before: string;
  balance_after: string;
  reference_id: string;
  description: string;
  created_at: string;
}

export interface DemoLedgerListResponse {
  items: DemoLedgerEntry[];
  total: number;
  limit: number;
  offset: number;
}

export interface TradeSnapshotRecord {
  id: number;
  snapshot_type: string;
  market_type: string;
  price: string;
  provider_timestamp: string;
  received_at: string;
}

export interface TradeEventRecord {
  id: number;
  event_type: string;
  previous_status: string | null;
  new_status: string;
  event_payload: Record<string, unknown> | null;
  created_at: string;
}

export interface TradeDetailFull extends TradeRecord {
  provider_name: string | null;
  snapshots: TradeSnapshotRecord[];
  events: TradeEventRecord[];
  ledger_entries: DemoLedgerEntry[];
}

export interface DemoHistoryQueryParams {
  status?: string;
  market_mode?: string;
  category?: string;
  date_from?: string;
  date_to?: string;
  search?: string;
  sort_by?: string;
  sort_dir?: "asc" | "desc";
  limit?: number;
  offset?: number;
}

export interface PlaceTradePayload {
  account_id: number;
  asset_id: number;
  market_type: "LIVE" | "OTC";
  direction: "CALL" | "PUT";
  amount: string;
  expiry_seconds: number;
  expiry_mode?: "DURATION" | "CLOCK";
  client_request_timestamp?: string;
  idempotency_key: string;
}

export interface TradingClockResponse {
  server_time: string;
  window: "WINDOW_A" | "WINDOW_B";
  expiry_timestamp: string;
  seconds_remaining_in_window: number;
  next_window_at: string;
}

export interface TradingConfigResponse {
  demo_trading_enabled: boolean;
  real_trading_enabled: boolean;
  supported_expiries: number[];
  suggested_amounts: number[];
  quick_amounts: number[];
  default_amount: string;
  amount_precision: number;
  max_quote_age_seconds: number;
  draw_policy: string;
  settlement_retry_limit: number;
  payout_disclaimer: string;
}

export interface AssetTradeConfiguration {
  asset_id: number;
  symbol: string;
  display_name: string;
  category_code: string | null;
  market_type: "LIVE" | "OTC";
  is_tradable: boolean;
  status: string;
  supported_expiries: number[];
  payout_percentage: string | null;
  payout_available: boolean;
  minimum_amount: string;
  maximum_amount: string;
  amount_precision: number;
  suggested_amounts: number[];
  draw_policy: string;
  payout_note: string;
}

export interface AssetPayoutResponse {
  asset_id: number;
  symbol: string;
  market_mode: "LIVE" | "OTC";
  account_type: "DEMO" | "REAL";
  expiry_seconds: number | null;
  payout_available: boolean;
  payout_percentage: string | null;
  draw_policy: string;
  message: string;
  disclaimer: string;
}

export interface TradingAccountSummary {
  has_active_account: boolean;
  active_account: TradingAccount | null;
  demo_account: TradingAccount | null;
  real_account_enabled: boolean;
  real_trading_blocked_reason: string;
  accounts: TradingAccount[];
}

export interface OrderPreviewPayload {
  account_id?: number | null;
  asset_id: number;
  market_mode: "LIVE" | "OTC";
  direction: "CALL" | "PUT";
  amount: string;
  expiry_seconds: number;
}

export interface OrderPreviewResponse {
  valid: boolean;
  can_execute_demo: boolean;
  blocking_reason: string | null;
  validation_errors: string[];
  asset_id: number;
  asset_symbol: string;
  asset_name: string;
  category_code: string | null;
  market_mode: "LIVE" | "OTC";
  account_id: number | null;
  account_type: "DEMO" | "REAL";
  currency: string;
  available_balance: string | null;
  direction: "CALL" | "PUT";
  amount: string;
  expiry_seconds: number;
  reference_price: string | null;
  market_data_timestamp: string | null;
  quote_status: string;
  is_quote_fresh: boolean;
  payout_available: boolean;
  payout_percentage: string | null;
  potential_profit: string | null;
  potential_return: string | null;
  disclaimer: string;
}

export interface DemoOrderHandoffResponse {
  order_request_id: number;
  idempotency_key: string;
  status: string;
  message: string;
  trade: TradeRecord;
}

export const tradeService = {
  async getTradingConfig(): Promise<TradingConfigResponse> {
    const { data } = await apiClient.get<TradingConfigResponse>("/trading/config");
    return data;
  },

  async getTradingAccount(): Promise<TradingAccountSummary> {
    const { data } = await apiClient.get<TradingAccountSummary>("/trading/account");
    return data;
  },

  async getAssetConfiguration(assetId: number): Promise<AssetTradeConfiguration> {
    const { data } = await apiClient.get<AssetTradeConfiguration>(
      `/trading/assets/${assetId}/configuration`
    );
    return data;
  },

  async getAssetPayout(
    assetId: number,
    params?: {
      account_type?: "DEMO" | "REAL";
      expiry_seconds?: number;
      market_mode?: "LIVE" | "OTC";
    }
  ): Promise<AssetPayoutResponse> {
    const { data } = await apiClient.get<AssetPayoutResponse>(
      `/trading/assets/${assetId}/payout`,
      { params }
    );
    return data;
  },

  async getTradingClock(): Promise<TradingClockResponse> {
    const { data } = await apiClient.get<TradingClockResponse>("/trading/clock");
    return data;
  },

  async previewOrder(payload: OrderPreviewPayload): Promise<OrderPreviewResponse> {
    const { data } = await apiClient.post<OrderPreviewResponse>(
      "/trading/orders/preview",
      payload
    );
    return data;
  },

  async submitDemoOrder(payload: PlaceTradePayload): Promise<DemoOrderHandoffResponse> {
    const { data } = await apiClient.post<DemoOrderHandoffResponse>(
      "/trading/demo/orders",
      payload
    );
    return data;
  },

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

  async getDemoAccount(): Promise<DemoAccountDetail> {
    const { data } = await apiClient.get<DemoAccountDetail>("/demo/account");
    return data;
  },

  async getDemoLedger(limit = 50, offset = 0): Promise<DemoLedgerListResponse> {
    const { data } = await apiClient.get<DemoLedgerListResponse>("/demo/account/ledger", {
      params: { limit, offset },
    });
    return data;
  },

  async listDemoHistory(params?: DemoHistoryQueryParams): Promise<TradeListResponse> {
    const { data } = await apiClient.get<TradeListResponse>("/demo/history", { params });
    return data;
  },

  async getDemoTradeDetail(tradeId: number): Promise<TradeDetailFull> {
    const { data } = await apiClient.get<TradeDetailFull>(`/demo/trades/${tradeId}`);
    return data;
  },
};
