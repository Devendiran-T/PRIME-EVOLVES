export type MarketType = "LIVE" | "OTC";
export type MarketSortOption =
  | "default"
  | "alphabetical"
  | "name"
  | "gain"
  | "loss"
  | "recent";
export type MarketAvailabilityFilter = "ALL" | "AVAILABLE" | "UNAVAILABLE";

export interface AssetCategory {
  id: number;
  code: string;
  name: string;
  description: string | null;
  sort_order: number;
  status: string;
}

export interface MarketSessionInfo {
  day_of_week: number;
  open_time_utc: string;
  close_time_utc: string;
  is_24_7: boolean;
  status: string;
}

export interface Asset {
  id: number;
  symbol: string;
  display_name: string;
  category_id: number;
  category_code: string | null;
  category_name: string | null;
  market_type: MarketType;
  base_currency: string | null;
  quote_currency: string | null;
  exchange?: string | null;
  instrument_type?: string | null;
  price_unit?: string | null;
  price_precision: number;
  min_price_increment: string;
  is_tradable: boolean;
  is_active: boolean;
  status: string;
  supported_timeframes: string[];
  supported_expiry_options: number[];
  min_trade_amount: string;
  max_trade_amount: string;
  payout_percentage: string | null;
  last_data_update_at: string | null;
  primary_provider_code: string | null;
  provider_name?: string | null;
  provider_status?: string | null;
  latest_price?: string | null;
  price_change_pct?: string | null;
  open_price?: string | null;
  high_price?: string | null;
  low_price?: string | null;
  prev_close_price?: string | null;
  sessions?: MarketSessionInfo[];
}

export interface AssetListResponse {
  items: Asset[];
  total: number;
  page?: number;
  page_size?: number;
  total_pages?: number;
}

export interface FavoriteAssetItem {
  asset_id: number;
  market_type: MarketType;
  sort_order: number;
  created_at: string;
  asset: Asset;
}

export interface ProviderStatus {
  code: string;
  name: string;
  category_scope: string;
  market_type: string;
  status: string;
  connected: boolean;
  last_heartbeat_at: string | null;
  last_error: string | null;
}

export interface MarketFeedStatusSummary {
  live_available: boolean;
  otc_available: boolean;
  live_providers_total: number;
  live_providers_connected: number;
  otc_providers_total: number;
  otc_providers_connected: number;
  message: string;
  last_updated_at: string | null;
  providers: ProviderStatus[];
}

export interface AccountTypeInfo {
  account_type: "DEMO" | "REAL";
  display_name: string;
  enabled: boolean;
  description: string;
  requires_legal_authorization: boolean;
}
