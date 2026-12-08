import { apiClient } from "./apiClient";
import type {
  AnalyticsRange,
  BalanceHistoryPoint,
  DemoResetResponse,
  DemoWallet,
  StatementFormat,
  StatementPreview,
  TransactionQueryParams,
  WalletAnalytics,
  WalletBalance,
  WalletSummary,
  WalletTransaction,
  WalletTransactionListResponse,
} from "../types/wallet";

export const walletService = {
  async getWallet(accountId?: number): Promise<DemoWallet> {
    const { data } = await apiClient.get<DemoWallet>("/wallet", {
      params: accountId ? { account_id: accountId } : undefined,
    });
    return data;
  },

  async getBalance(accountId?: number): Promise<WalletBalance> {
    const { data } = await apiClient.get<WalletBalance>("/wallet/balance", {
      params: accountId ? { account_id: accountId } : undefined,
    });
    return data;
  },

  async getSummary(accountId?: number): Promise<WalletSummary> {
    const { data } = await apiClient.get<WalletSummary>("/wallet/summary", {
      params: accountId ? { account_id: accountId } : undefined,
    });
    return data;
  },

  async resetDemoBalance(
    reason: string,
    accountId?: number
  ): Promise<DemoResetResponse> {
    const { data } = await apiClient.post<DemoResetResponse>(
      "/wallet/demo/reset",
      { reason, confirm: true },
      { params: accountId ? { account_id: accountId } : undefined }
    );
    return data;
  },

  async listTransactions(
    params: TransactionQueryParams = {}
  ): Promise<WalletTransactionListResponse> {
    const cleanParams = Object.fromEntries(
      Object.entries(params).filter(
        ([, val]) => val !== undefined && val !== ""
      )
    );
    const { data } = await apiClient.get<WalletTransactionListResponse>(
      "/wallet/transactions",
      { params: cleanParams }
    );
    return data;
  },

  async getTransactionDetail(
    transactionId: number
  ): Promise<WalletTransaction> {
    const { data } = await apiClient.get<WalletTransaction>(
      `/wallet/transactions/${transactionId}`
    );
    return data;
  },

  async getStatementPreview(params?: {
    account_id?: number;
    date_from?: string;
    date_to?: string;
    tx_type?: string;
  }): Promise<StatementPreview> {
    const { data } = await apiClient.get<StatementPreview>("/wallet/statements", {
      params,
    });
    return data;
  },

  async exportStatement(payload: {
    format: StatementFormat;
    account_id?: number;
    date_from?: string;
    date_to?: string;
    tx_type?: string;
  }): Promise<Blob> {
    const { account_id, ...body } = payload;
    const { data } = await apiClient.post<Blob>(
      "/wallet/statements/export",
      body,
      {
        params: account_id ? { account_id } : undefined,
        responseType: "blob",
      }
    );
    return data;
  },

  async getAnalytics(
    range: AnalyticsRange = "30d",
    accountId?: number
  ): Promise<WalletAnalytics> {
    const { data } = await apiClient.get<WalletAnalytics>("/wallet/analytics", {
      params: { range, ...(accountId ? { account_id: accountId } : {}) },
    });
    return data;
  },

  async getBalanceHistory(
    range: AnalyticsRange = "30d",
    accountId?: number
  ): Promise<BalanceHistoryPoint[]> {
    const { data } = await apiClient.get<BalanceHistoryPoint[]>(
      "/wallet/balance-history",
      {
        params: { range, ...(accountId ? { account_id: accountId } : {}) },
      }
    );
    return data;
  },

  async getWalletsOverview(): Promise<{
    items: Array<{
      wallet_id: number | null;
      account_id: number | null;
      account_type: "DEMO" | "LIVE";
      currency: string;
      status: string;
      available_balance: string;
      reserved_balance: string;
      total_balance: string;
      real_money_enabled: boolean;
      label: string;
      notice: string;
    }>;
    live_wallet_enabled: boolean;
    live_wallet_notice: string;
  }> {
    const { data } = await apiClient.get("/wallets");
    return data;
  },

  async getTransactionLedger(transactionId: number): Promise<{
    transaction_id: number;
    transaction_reference: string;
    journal: {
      id: number;
      journal_reference: string;
      status: string;
      posted_at: string;
    } | null;
    debit_entries: Array<{
      id: number;
      account_code: string;
      account_name: string;
      debit_amount: string;
      credit_amount: string;
      currency_code: string;
    }>;
    credit_entries: Array<{
      id: number;
      account_code: string;
      account_name: string;
      debit_amount: string;
      credit_amount: string;
      currency_code: string;
    }>;
  }> {
    const { data } = await apiClient.get(`/transactions/${transactionId}/ledger`);
    return data;
  },

  async getWalletReconciliation(walletId: number): Promise<{
    wallet_id: number;
    status: "MATCHED" | "MISMATCHED";
    journal_total_debits: string;
    journal_total_credits: string;
    journals_balanced: boolean;
    delta: string;
  }> {
    const { data } = await apiClient.get(`/wallets/${walletId}/reconciliation`);
    return data;
  },
};
