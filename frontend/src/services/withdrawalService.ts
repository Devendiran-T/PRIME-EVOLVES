import { apiClient } from "./apiClient";

export interface PayoutMethod {
  id: number;
  method_code: string;
  method_name: string;
  category: string;
  provider_code: string;
  environment: string;
  supported_currencies: string[];
  minimum_amount: string;
  maximum_amount: string;
  fee_configuration: { type?: string; value?: string };
  processing_time: string;
  verification_required: boolean;
  is_enabled: boolean;
}

export interface WithdrawalOverview {
  environment: string;
  production_withdrawals_enabled: boolean;
  sandbox_payout_enabled: boolean;
  wallet_reference: string;
  currency: string;
  available_balance: string;
  eligible_balance: string;
  pending_withdrawal_amount: string;
  demo_balance_isolated: boolean;
  kyc_status: string;
  daily_limit: string;
  daily_used: string;
  daily_remaining: string;
  monthly_limit: string;
  monthly_used: string;
  monthly_remaining: string;
}

export interface PayoutDestination {
  id: number;
  method_id: number;
  method_code: string;
  method_name: string;
  destination_type: string;
  account_holder_name: string;
  masked_destination: string;
  currency: string;
  country: string;
  verification_status: string;
  verification_reference: string | null;
  verified_at: string | null;
  is_default: boolean;
  is_active: boolean;
  created_at: string;
}

export interface WithdrawalStatusHistoryItem {
  previous_status: string | null;
  new_status: string;
  reason: string | null;
  changed_by: string;
  created_at: string;
}

export interface WithdrawalRecord {
  id: number;
  withdrawal_reference: string;
  method_code: string;
  method_name: string;
  provider_code: string;
  environment: string;
  payout_destination_id: number;
  masked_destination: string;
  requested_amount: string;
  currency: string;
  fee_amount: string;
  final_payout_amount: string;
  status: string;
  reservation_state: string;
  provider_payout_reference: string | null;
  review_reason: string | null;
  failure_reason: string | null;
  requested_at: string;
  approved_at: string | null;
  completed_at: string | null;
  created_at: string;
  status_history?: WithdrawalStatusHistoryItem[];
}

export interface WithdrawalHistoryResponse {
  items: WithdrawalRecord[];
  total: number;
}

export interface PayoutWebhookAckResponse {
  received: boolean;
  duplicate: boolean;
  withdrawal_reference: string | null;
  status: string | null;
  message: string;
}

export const withdrawalService = {
  async getOverview(): Promise<WithdrawalOverview> {
    const res = await apiClient.get<WithdrawalOverview>("/withdrawals/overview");
    return res.data;
  },

  async getMethods(): Promise<PayoutMethod[]> {
    const res = await apiClient.get<PayoutMethod[]>("/withdrawals/methods");
    return res.data;
  },

  async getDestinations(): Promise<PayoutDestination[]> {
    const res = await apiClient.get<PayoutDestination[]>("/withdrawals/destinations");
    return res.data;
  },

  async addDestination(payload: {
    method_code: string;
    account_holder_name: string;
    currency: string;
    country: string;
    details: Record<string, string>;
    set_as_default?: boolean;
  }): Promise<PayoutDestination> {
    const res = await apiClient.post<PayoutDestination>(
      "/withdrawals/destinations",
      payload
    );
    return res.data;
  },

  async verifyDestination(
    destinationId: number,
    simulateFail = false
  ): Promise<PayoutDestination> {
    const res = await apiClient.post<PayoutDestination>(
      `/withdrawals/destinations/${destinationId}/verify`,
      { simulate_fail: simulateFail }
    );
    return res.data;
  },

  async setDefaultDestination(destinationId: number): Promise<PayoutDestination> {
    const res = await apiClient.patch<PayoutDestination>(
      `/withdrawals/destinations/${destinationId}/default`
    );
    return res.data;
  },

  async deleteDestination(destinationId: number): Promise<void> {
    await apiClient.delete(`/withdrawals/destinations/${destinationId}`);
  },

  async createWithdrawal(payload: {
    method_code: string;
    payout_destination_id: number;
    amount: number;
    currency: string;
    idempotency_key?: string;
  }): Promise<WithdrawalRecord> {
    const res = await apiClient.post<WithdrawalRecord>("/withdrawals/create", payload);
    return res.data;
  },

  async getHistory(params?: {
    status?: string;
    currency?: string;
    limit?: number;
    offset?: number;
  }): Promise<WithdrawalHistoryResponse> {
    const res = await apiClient.get<WithdrawalHistoryResponse>(
      "/withdrawals/history",
      { params }
    );
    return res.data;
  },

  async getDetail(withdrawalReference: string): Promise<WithdrawalRecord> {
    const res = await apiClient.get<WithdrawalRecord>(
      `/withdrawals/${encodeURIComponent(withdrawalReference)}`
    );
    return res.data;
  },

  async cancelWithdrawal(withdrawalReference: string): Promise<WithdrawalRecord> {
    const res = await apiClient.post<WithdrawalRecord>(
      `/withdrawals/${encodeURIComponent(withdrawalReference)}/cancel`
    );
    return res.data;
  },

  async simulateSandboxPayout(
    withdrawalReference: string,
    outcome: "COMPLETED" | "FAILED" | "REJECTED"
  ): Promise<PayoutWebhookAckResponse> {
    const res = await apiClient.post<PayoutWebhookAckResponse>(
      "/payouts/sandbox/simulate",
      {
        withdrawal_reference: withdrawalReference,
        outcome,
      }
    );
    return res.data;
  },
};
