import { apiClient } from "./apiClient";
import type { BackendNotification } from "./notificationService";
import type { AuthUser } from "../types/auth";
import type { AssetCategory } from "../types/market";

export type AnalyticsPeriod = "today" | "7d" | "30d" | "all";

export interface DashboardBalance {
  account_id: number | null;
  account_number: string | null;
  account_type: "DEMO" | "REAL";
  currency: string;
  total_balance: string;
  available_balance: string;
  reserved_balance: string;
  is_virtual_funds: boolean;
  real_trading_enabled: boolean;
}

export interface DashboardMarketItem {
  id: number;
  symbol: string;
  display_name: string;
  category_code: string;
  category_name: string;
  market_type: "LIVE" | "OTC";
  status: string;
  is_tradable: boolean;
  payout_percentage: string | null;
  latest_price: string | null;
  movement_pct: string | null;
  provider_code: string | null;
  quote_timestamp: string | null;
}

export interface DashboardTradeItem {
  id: number;
  public_trade_id: string;
  asset_symbol: string;
  market_type: "LIVE" | "OTC";
  direction: "CALL" | "PUT";
  amount: string;
  currency: string;
  entry_price: string;
  settlement_price: string | null;
  expiry_timestamp: string;
  status: string;
  result: string | null;
  profit_loss: string | null;
  created_at: string;
}

export interface DashboardTransactionItem {
  id: number;
  transaction_reference: string;
  transaction_type: string;
  amount: string;
  currency: string;
  status: string;
  description: string;
  created_at: string;
}

export interface DashboardAlert {
  code: string;
  title: string;
  message: string;
  severity: "info" | "warning" | "danger" | "success";
  action_label: string;
  action_route: string;
}

export interface DashboardTrendPoint {
  label: string;
  cumulative_pnl: string;
  trade_pnl: string;
  timestamp: string;
}

export interface DashboardAnalytics {
  period: AnalyticsPeriod;
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  draw_trades: number;
  win_rate: string;
  net_pnl: string;
  currency: string;
  trend_points: DashboardTrendPoint[];
}

export interface DashboardOverview {
  user: AuthUser;
  first_name: string;
  balance: DashboardBalance;
  verification_alerts: DashboardAlert[];
  market_overview: {
    categories: AssetCategory[];
    items: DashboardMarketItem[];
  };
  watchlist: DashboardMarketItem[];
  recent_trades: DashboardTradeItem[];
  recent_transactions: DashboardTransactionItem[];
  notifications: {
    unread_count: number;
    items: BackendNotification[];
  };
  analytics: DashboardAnalytics;
}

export const dashboardService = {
  async getOverview(period: AnalyticsPeriod = "30d"): Promise<DashboardOverview> {
    const { data } = await apiClient.get<DashboardOverview>("/dashboard/overview", {
      params: { period },
    });
    return data;
  },

  async getAnalytics(period: AnalyticsPeriod): Promise<DashboardAnalytics> {
    const { data } = await apiClient.get<DashboardAnalytics>("/dashboard/analytics", {
      params: { period },
    });
    return data;
  },

  async reorderWatchlist(assetIds: number[]): Promise<DashboardMarketItem[]> {
    const { data } = await apiClient.put<DashboardMarketItem[]>(
      "/dashboard/watchlist/reorder",
      { asset_ids: assetIds }
    );
    return data;
  },

  async markNotificationRead(id: number): Promise<void> {
    await apiClient.post(`/notifications/${id}/read`);
  },

  async deleteNotification(id: number): Promise<void> {
    await apiClient.delete(`/notifications/${id}`);
  },
};
