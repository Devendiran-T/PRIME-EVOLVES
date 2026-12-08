import { apiClient } from "./apiClient";

export interface PaymentMethod {
  id: number;
  method_code: string;
  display_name: string;
  method_type: "CARD" | "BANK_TRANSFER" | "CRYPTO" | "EWALLET" | string;
  provider_code: string;
  environment: string;
  supported_currencies: string[];
  min_amount: string;
  max_amount: string;
  fee_type: "PERCENT" | "FLAT" | string;
  fee_value: string;
  processing_time_label: string;
  is_enabled: boolean;
}

export interface DepositLimits {
  environment: string;
  production_deposits_enabled: boolean;
  sandbox_payment_enabled: boolean;
  kyc_status: string;
  daily_limit: string;
  daily_used: string;
  daily_remaining: string;
  daily_count_limit: number;
  daily_count_used: number;
  supported_settlement_currencies: string[];
}

export interface SandboxFundingWallet {
  wallet_reference: string;
  environment: string;
  is_production: boolean;
  currency: string;
  available_balance: string;
  pending_balance: string;
  total_deposited: string;
}

export interface DepositStatusHistoryItem {
  previous_status: string | null;
  new_status: string;
  source: string;
  notes: string | null;
  created_at: string;
}

export interface DepositRecord {
  id: number;
  deposit_reference: string;
  payment_method_code: string;
  payment_method_name: string;
  provider_code: string;
  environment: string;
  requested_amount: string;
  fee_amount: string;
  net_amount: string;
  requested_currency: string;
  settlement_currency: string;
  exchange_rate: string;
  credited_amount: string;
  status: string;
  is_credited: boolean;
  provider_session_id: string | null;
  provider_transaction_id: string | null;
  checkout_url: string | null;
  failure_reason: string | null;
  expires_at: string | null;
  confirmed_at: string | null;
  credited_at: string | null;
  created_at: string;
  status_history?: DepositStatusHistoryItem[];
}

export interface DepositHistoryResponse {
  items: DepositRecord[];
  total: number;
}

export interface WebhookAckResponse {
  received: boolean;
  duplicate: boolean;
  deposit_reference: string | null;
  status: string | null;
  message: string;
}

export const depositService = {
  async getPaymentMethods(): Promise<PaymentMethod[]> {
    const res = await apiClient.get<PaymentMethod[]>("/deposits/payment-methods");
    return res.data;
  },

  async getLimits(): Promise<DepositLimits> {
    const res = await apiClient.get<DepositLimits>("/deposits/limits");
    return res.data;
  },

  async getSandboxWallet(): Promise<SandboxFundingWallet> {
    const res = await apiClient.get<SandboxFundingWallet>("/deposits/sandbox-wallet");
    return res.data;
  },

  async createDeposit(payload: {
    payment_method_code: string;
    amount: number;
    currency: string;
    idempotency_key?: string;
    return_url?: string;
  }): Promise<DepositRecord> {
    const res = await apiClient.post<DepositRecord>("/deposits/create", payload);
    return res.data;
  },

  async getHistory(params?: {
    status?: string;
    limit?: number;
    offset?: number;
  }): Promise<DepositHistoryResponse> {
    const res = await apiClient.get<DepositHistoryResponse>("/deposits/history", {
      params,
    });
    return res.data;
  },

  async getDepositDetail(depositReference: string): Promise<DepositRecord> {
    const res = await apiClient.get<DepositRecord>(
      `/deposits/${encodeURIComponent(depositReference)}`
    );
    return res.data;
  },

  async cancelDeposit(depositReference: string): Promise<DepositRecord> {
    const res = await apiClient.post<DepositRecord>(
      `/deposits/${encodeURIComponent(depositReference)}/cancel`
    );
    return res.data;
  },

  async completeSandboxCheckout(
    depositReference: string,
    outcome: "SUCCEEDED" | "FAILED" | "EXPIRED" | "CANCELLED"
  ): Promise<WebhookAckResponse> {
    const res = await apiClient.post<WebhookAckResponse>("/payments/sandbox/complete", {
      deposit_reference: depositReference,
      outcome,
    });
    return res.data;
  },
};
