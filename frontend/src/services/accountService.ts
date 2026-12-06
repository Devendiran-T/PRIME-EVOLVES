import { apiClient } from "./apiClient";
import type { TradingAccount } from "../types/auth";
import type { AccountTypeInfo } from "../types/market";

export const accountService = {
  async listAccountTypes(): Promise<AccountTypeInfo[]> {
    const { data } = await apiClient.get<AccountTypeInfo[]>("/accounts/types");
    return data;
  },

  async listAccounts(): Promise<TradingAccount[]> {
    const { data } = await apiClient.get<TradingAccount[]>("/accounts");
    return data;
  },

  async getActiveAccount(): Promise<TradingAccount> {
    const { data } = await apiClient.get<TradingAccount>("/accounts/active");
    return data;
  },

  async createDemoAccount(currency = "USD"): Promise<TradingAccount> {
    const { data } = await apiClient.post<TradingAccount>("/accounts/demo", {
      currency,
    });
    return data;
  },

  async switchAccountMode(
    account_mode: "DEMO" | "REAL",
    account_id?: number
  ): Promise<TradingAccount> {
    const { data } = await apiClient.post<TradingAccount>("/accounts/switch", {
      account_mode,
      account_id,
    });
    return data;
  },
};
