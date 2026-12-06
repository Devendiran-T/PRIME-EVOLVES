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
};
