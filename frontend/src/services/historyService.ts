import { apiClient } from "./apiClient";
import type { DepositRecord } from "./depositService";
import type { PromotionalReward } from "./promotionsService";
import type { WithdrawalRecord } from "./withdrawalService";

export interface HistoryOverview {
  total_trades: number;
  open_trades: number;
  completed_trades: number;
  winning_trades: number;
  losing_trades: number;
  net_trading_result: string;
  total_deposits: string;
  total_withdrawals: string;
  total_rewards: string;
  currency: string;
}

export interface TradeHistoryItem {
  id: number;
  public_trade_id: string;
  account_type: string;
  asset_id: number;
  asset_symbol: string;
  asset_name: string;
  asset_class: string;
  market_type: string;
  provider_code: string;
  direction: string;
  amount: string;
  currency: string;
  payout_percentage: string;
  entry_price: string;
  exit_price: string | null;
  expiry_duration: number;
  entry_timestamp: string;
  expiry_timestamp: string;
  settlement_timestamp: string | null;
  remaining_seconds: number;
  profit_loss: string | null;
  total_return: string | null;
  status: string;
  result: string | null;
  created_at: string;
  events?: Array<{
    event_type: string;
    event_data: Record<string, unknown> | null;
    created_at: string;
  }>;
}

export interface TradingPerformance {
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate: string;
  total_invested: string;
  total_gross_payout: string;
  total_profit: string;
  total_loss: string;
  net_result: string;
  average_trade_amount: string;
  average_payout_rate: string;
  daily_activity: Array<{
    date: string;
    trade_count: number;
    winning_trades: number;
    losing_trades: number;
    net_pnl: string;
  }>;
  by_asset_class: Array<{
    group: string;
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    win_rate: string;
    net_pnl: string;
  }>;
  live_vs_otc: Array<{
    group: string;
    total_trades: number;
    winning_trades: number;
    losing_trades: number;
    win_rate: string;
    net_pnl: string;
  }>;
}

export interface WalletTxHistoryItem {
  id: number;
  transaction_reference: string;
  transaction_type: string;
  direction: string;
  debit: string;
  credit: string;
  currency: string;
  balance_after: string;
  description: string | null;
  related_trade_id: number | null;
  status: string;
  created_at: string;
}

export interface ActivityTimelineItem {
  id: string;
  module: string;
  activity_type: string;
  title: string;
  description: string;
  reference_id: string | null;
  status: string;
  timestamp: string;
}

export interface GlobalSearchHit {
  module: string;
  reference_id: string;
  title: string;
  subtitle: string;
  status: string;
  amount: string | null;
  currency: string | null;
  timestamp: string;
}

export interface ExportJob {
  job_reference: string;
  export_type: string;
  file_format: string;
  job_status: string;
  download_url: string;
  expires_at: string;
  created_at: string;
}

export const historyService = {
  async getOverview(): Promise<HistoryOverview> {
    const res = await apiClient.get<HistoryOverview>("/history/overview");
    return res.data;
  },

  async getActivity(params?: {
    activity_type?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ items: ActivityTimelineItem[]; total: number }> {
    const res = await apiClient.get<{ items: ActivityTimelineItem[]; total: number }>(
      "/history/activity",
      { params }
    );
    return res.data;
  },

  async getTrades(params?: {
    account_type?: string;
    market_type?: string;
    direction?: string;
    asset_class?: string;
    status?: string;
    outcome?: string;
    search?: string;
    date_from?: string;
    date_to?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ items: TradeHistoryItem[]; total: number }> {
    const res = await apiClient.get<{ items: TradeHistoryItem[]; total: number }>(
      "/history/trades",
      { params }
    );
    return res.data;
  },

  async getOpenTrades(): Promise<TradeHistoryItem[]> {
    const res = await apiClient.get<TradeHistoryItem[]>("/history/trades/open");
    return res.data;
  },

  async getTradeDetail(tradeId: string): Promise<TradeHistoryItem> {
    const res = await apiClient.get<TradeHistoryItem>(
      `/history/trades/${encodeURIComponent(tradeId)}`
    );
    return res.data;
  },

  async getPerformance(): Promise<TradingPerformance> {
    const res = await apiClient.get<TradingPerformance>("/history/performance");
    return res.data;
  },

  async getDeposits(params?: {
    limit?: number;
    offset?: number;
  }): Promise<{ items: DepositRecord[]; total: number }> {
    const res = await apiClient.get<{ items: DepositRecord[]; total: number }>(
      "/history/deposits",
      { params }
    );
    return res.data;
  },

  async getWithdrawals(params?: {
    limit?: number;
    offset?: number;
  }): Promise<{ items: WithdrawalRecord[]; total: number }> {
    const res = await apiClient.get<{ items: WithdrawalRecord[]; total: number }>(
      "/history/withdrawals",
      { params }
    );
    return res.data;
  },

  async getWalletTransactions(params?: {
    limit?: number;
    offset?: number;
  }): Promise<{ items: WalletTxHistoryItem[]; total: number }> {
    const res = await apiClient.get<{ items: WalletTxHistoryItem[]; total: number }>(
      "/history/wallet-transactions",
      { params }
    );
    return res.data;
  },

  async getRewards(params?: {
    limit?: number;
    offset?: number;
  }): Promise<{ items: PromotionalReward[]; total: number }> {
    const res = await apiClient.get<{ items: PromotionalReward[]; total: number }>(
      "/history/rewards",
      { params }
    );
    return res.data;
  },

  async search(q: string): Promise<{ query: string; items: GlobalSearchHit[]; total: number }> {
    const res = await apiClient.get<{ query: string; items: GlobalSearchHit[]; total: number }>(
      "/history/search",
      { params: { q } }
    );
    return res.data;
  },

  async createExport(payload: {
    export_type:
      | "TRADES"
      | "DEPOSITS"
      | "WITHDRAWALS"
      | "WALLET_TRANSACTIONS"
      | "REWARDS"
      | "ACTIVITY";
    file_format: "CSV" | "PDF";
  }): Promise<ExportJob> {
    const res = await apiClient.post<ExportJob>("/history/exports", payload);
    return res.data;
  },

  async downloadExport(jobReference: string): Promise<Blob> {
    const res = await apiClient.get<Blob>(
      `/history/exports/${encodeURIComponent(jobReference)}/download`,
      { responseType: "blob" }
    );
    return res.data;
  },
};
