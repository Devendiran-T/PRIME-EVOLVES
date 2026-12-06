export type MarketType = "LIVE" | "OTC";

export interface AssetCategory {
  id: number;
  code: string;
  name: string;
  description: string | null;
  sort_order: number;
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
}

export interface AssetListResponse {
  items: Asset[];
  total: number;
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

export interface AccountTypeInfo {
  account_type: "DEMO" | "REAL";
  display_name: string;
  enabled: boolean;
  description: string;
  requires_legal_authorization: boolean;
}
