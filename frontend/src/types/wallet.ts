export type WalletTxStatus = "COMPLETED" | "PENDING" | "FAILED" | "REVERSED";

export type WalletFilterScope =
  | "ALL"
  | "CREDITS"
  | "DEBITS"
  | "TRADE_ACTIVITY"
  | "PROFIT"
  | "LOSS";

export type AnalyticsRange = "7d" | "30d" | "90d" | "all";
export type StatementFormat = "CSV" | "PDF";

export interface DemoWallet {
  id: number;
  user_id: number;
  account_id: number;
  account_number: string;
  account_type: string;
  currency: string;
  initial_balance: string;
  current_balance: string;
  available_balance: string;
  reserved_balance: string;
  total_profit: string;
  total_loss: string;
  net_pnl: string;
  status: string;
  real_funding_enabled: boolean;
  created_at: string;
  updated_at: string;
}

export interface WalletBalance {
  wallet_id: number;
  account_id: number;
  account_type: string;
  currency: string;
  total_balance: string;
  available_balance: string;
  reserved_balance: string;
  total_profit: string;
  total_loss: string;
  net_pnl: string;
  real_funding_enabled: boolean;
  updated_at: string;
}

export interface WalletSummary {
  wallet: DemoWallet;
  total_credits: string;
  total_debits: string;
  total_reserved: string;
  total_released: string;
  total_profit: string;
  total_loss: string;
  net_pnl: string;
  open_trades_count: number;
  reset_count: number;
  can_reset: boolean;
  reset_block_reason: string | null;
  reconciled: boolean;
  reconciliation_delta: string;
}

export interface DemoResetResponse {
  wallet: DemoWallet;
  previous_balance: string;
  reset_balance: string;
  transaction_reference: string;
  reset_at: string;
}

export interface WalletTransaction {
  id: number;
  wallet_id: number;
  transaction_reference: string;
  transaction_type: string;
  amount: string;
  previous_balance: string;
  new_balance: string;
  status: WalletTxStatus | string;
  related_trade_id: number | null;
  description: string;
  metadata_json: Record<string, unknown> | null;
  created_at: string;
}

export interface WalletTransactionListResponse {
  items: WalletTransaction[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
}

export interface BalanceHistoryPoint {
  timestamp: string;
  balance: string;
  available_balance: string;
  reserved_balance: string;
  transaction_type: string;
  transaction_reference: string;
}

export interface WalletAnalytics {
  range: AnalyticsRange;
  currency: string;
  current_balance: string;
  available_balance: string;
  reserved_balance: string;
  total_credits: string;
  total_reserved_volume: string;
  total_profits: string;
  total_losses: string;
  net_pnl: string;
  transaction_count: number;
  history: BalanceHistoryPoint[];
}

export interface StatementPreview {
  brand: string;
  notice: string;
  account_reference: string;
  account_type: string;
  currency: string;
  generated_at: string;
  opening_balance: string;
  closing_balance: string;
  total_profit: string;
  total_loss: string;
  net_pnl: string;
  transaction_count: number;
  transactions: WalletTransaction[];
}

export interface TransactionQueryParams {
  account_id?: number;
  page?: number;
  page_size?: number;
  scope?: WalletFilterScope;
  tx_type?: string;
  status?: string;
  search?: string;
  date_from?: string;
  date_to?: string;
}
