import type { AuthUser } from "../types/auth";
import { apiClient } from "./apiClient";

export interface AdminOverview {
  total_users: number;
  active_accounts: number;
  total_assets: number;
  tradable_assets: number;
  real_trading_enabled: boolean;
}

export interface AdminDashboardOverview {
  total_registered_users: number;
  active_users: number;
  suspended_users: number;
  pending_kyc_reviews: number;
  approved_kyc_accounts: number;
  total_demo_trades: number;
  open_trades: number;
  settled_trades: number;
  pending_deposits: number;
  confirmed_deposits: number;
  pending_withdrawals: number;
  completed_withdrawals: number;
  total_demo_wallet_balances: string;
  open_support_tickets: number;
  real_trading_enabled: boolean;
  production_deposits_enabled: boolean;
  production_withdrawals_enabled: boolean;
  production_promotions_enabled: boolean;
}

export interface IntegrationHealthItem {
  service_name: string;
  status: string;
  environment: string;
  details: string;
}

export interface AdminKycItem {
  id: number;
  user_id: number;
  email: string;
  full_name: string;
  document_type: string;
  country: string;
  verification_status: string;
  review_notes: string | null;
  submitted_at: string;
}

export interface AdminAssetItem {
  id: number;
  symbol: string;
  display_name: string;
  asset_class: string;
  market_type: string;
  is_active: boolean;
  is_tradable: boolean;
}

export interface AdminProviderItem {
  id: number;
  provider_name: string;
  provider_code: string;
  provider_type: string;
  environment: string;
  is_enabled: boolean;
  health_status: string;
}

export interface AdminTradeItem {
  id: number;
  trade_reference: string;
  user_id: number;
  market_type: string;
  direction: string;
  amount: string;
  status: string;
  result: string | null;
  created_at: string;
}

export interface AdminDepositItem {
  id: number;
  deposit_reference: string;
  user_id: number;
  requested_amount: string;
  currency: string;
  status: string;
  environment: string;
  created_at: string;
}

export interface AdminWithdrawalItem {
  id: number;
  withdrawal_reference: string;
  user_id: number;
  requested_amount: string;
  final_payout_amount: string;
  currency: string;
  masked_destination: string;
  status: string;
  environment: string;
  requested_at: string | null;
}

export interface AdminWalletItem {
  id: number;
  user_id: number;
  currency: string;
  available_balance: string;
  reserved_balance: string;
  total_balance: string;
}

export interface AdminLedgerItem {
  id: number;
  reference: string;
  user_id: number;
  entry_type: string;
  amount: string;
  balance_after: string;
  description: string;
  created_at: string;
}

export interface AdminPromotionItem {
  id: number;
  campaign_code: string;
  title: string;
  campaign_type: string;
  status: string;
  bonus_percentage: string | null;
  max_bonus_amount: string | null;
}

export interface AdminSupportTicketItem {
  id: number;
  ticket_reference: string;
  user_id: number;
  subject: string;
  category: string;
  priority: string;
  status: string;
  assigned_agent_id: number | null;
  created_at: string;
}

export interface AdminSupportTicketDetail {
  id: number;
  ticket_reference: string;
  user_id: number;
  subject: string;
  category: string;
  priority: string;
  status: string;
  assigned_agent_id: number | null;
  messages: Array<{
    id: number;
    sender_type: string;
    message: string;
    is_internal: boolean;
    created_at: string;
  }>;
}

export interface AdminDeliveryLogItem {
  id: number;
  user_id: number;
  channel: string;
  recipient: string;
  subject: string;
  status: string;
  created_at: string;
}

export interface AdminAuditLogItem {
  audit_reference: string;
  actor_user_id: number;
  role_name: string;
  action: string;
  target_entity: string;
  target_id: string | null;
  previous_value: Record<string, unknown> | null;
  new_value: Record<string, unknown> | null;
  reason: string | null;
  created_at: string;
}

export interface AdminRoleItem {
  id: number;
  role_code: string;
  role_name: string;
  description: string;
  permissions: string[];
}

export interface ComplianceGateItem {
  gate_code: string;
  gate_name: string;
  approval_status: string;
  is_approved: boolean;
  approval_authority: string;
  jurisdiction: string;
  evidence_reference: string | null;
  notes: string;
}

export interface AdminComplianceGatesResponse {
  real_money_ready: boolean;
  gates: ComplianceGateItem[];
}

export interface AdminSettingsResponse {
  real_money_gates: {
    real_trading_enabled: boolean;
    production_deposits_enabled: boolean;
    production_withdrawals_enabled: boolean;
    production_promotions_enabled: boolean;
  };
  feature_flags: Array<{
    flag_key: string;
    is_enabled: boolean;
    description: string;
  }>;
}

export const adminService = {
  async getOverview(): Promise<AdminOverview> {
    const { data } = await apiClient.get<AdminOverview>("/admin/overview");
    return data;
  },

  async listUsers(): Promise<AuthUser[]> {
    const { data } = await apiClient.get<AuthUser[]>("/admin/users");
    return data;
  },

  async getDashboardOverview(): Promise<AdminDashboardOverview> {
    const { data } = await apiClient.get<AdminDashboardOverview>("/admin/dashboard/overview");
    return data;
  },

  async getIntegrationHealth(): Promise<IntegrationHealthItem[]> {
    const { data } = await apiClient.get<IntegrationHealthItem[]>("/admin/dashboard/health");
    return data;
  },

  async getTradingLatency(limit = 20): Promise<{
    sample_count: number;
    avg_total_ms: number;
    p50_total_ms: number;
    p95_total_ms: number;
    avg_validation_ms: number;
    avg_provider_ms: number;
    avg_db_ms: number;
    avg_ack_ms: number;
    recent_traces: Array<{
      public_trade_id: string;
      symbol: string;
      market_type: string;
      direction: string;
      expiry_mode: string;
      validation_ms: number;
      provider_ms: number;
      db_ms: number;
      ack_ms: number;
      total_ms: number;
      recorded_at: string;
    }>;
  }> {
    const { data } = await apiClient.get(`/admin/trading/latency`, {
      params: { limit },
    });
    return data;
  },

  async updateUserStatus(
    userId: number,
    status: "ACTIVE" | "SUSPENDED",
    reason: string
  ): Promise<{ user_id: string; status: string }> {
    const { data } = await apiClient.patch<{ user_id: string; status: string }>(
      `/admin/users/${userId}/status`,
      { status, reason }
    );
    return data;
  },

  async listKycQueue(): Promise<AdminKycItem[]> {
    const { data } = await apiClient.get<AdminKycItem[]>("/admin/kyc");
    return data;
  },

  async reviewKyc(
    submissionId: number,
    decision: "APPROVED" | "REJECTED" | "RESUBMISSION_REQUIRED",
    reviewNotes: string
  ): Promise<unknown> {
    const { data } = await apiClient.post(
      `/admin/kyc/submissions/${submissionId}/review`,
      { decision, review_notes: reviewNotes }
    );
    return data;
  },

  async listAssets(): Promise<AdminAssetItem[]> {
    const { data } = await apiClient.get<AdminAssetItem[]>("/admin/assets");
    return data;
  },

  async patchAsset(
    assetId: number,
    payload: { display_name?: string; is_active?: boolean; is_tradable?: boolean }
  ): Promise<AdminAssetItem> {
    const { data } = await apiClient.patch<AdminAssetItem>(`/admin/assets/${assetId}`, payload);
    return data;
  },

  async listProviders(): Promise<AdminProviderItem[]> {
    const { data } = await apiClient.get<AdminProviderItem[]>("/admin/providers");
    return data;
  },

  async listTrades(): Promise<AdminTradeItem[]> {
    const { data } = await apiClient.get<AdminTradeItem[]>("/admin/trades");
    return data;
  },

  async listDeposits(): Promise<AdminDepositItem[]> {
    const { data } = await apiClient.get<AdminDepositItem[]>("/admin/deposits");
    return data;
  },

  async listWithdrawals(): Promise<AdminWithdrawalItem[]> {
    const { data } = await apiClient.get<AdminWithdrawalItem[]>("/admin/withdrawals");
    return data;
  },

  async reviewWithdrawal(
    withdrawalId: number,
    decision: "APPROVE" | "REJECT" | "HOLD",
    reason: string
  ): Promise<{ withdrawal_reference: string; status: string; reservation_state: string }> {
    const { data } = await apiClient.post<{
      withdrawal_reference: string;
      status: string;
      reservation_state: string;
    }>(`/admin/withdrawals/${withdrawalId}/review`, { decision, reason });
    return data;
  },

  async listWallets(): Promise<AdminWalletItem[]> {
    const { data } = await apiClient.get<AdminWalletItem[]>("/admin/wallets");
    return data;
  },

  async listLedger(): Promise<AdminLedgerItem[]> {
    const { data } = await apiClient.get<AdminLedgerItem[]>("/admin/ledger");
    return data;
  },

  async listPromotions(): Promise<AdminPromotionItem[]> {
    const { data } = await apiClient.get<AdminPromotionItem[]>("/admin/promotions");
    return data;
  },

  async patchPromotion(
    promotionId: number,
    status: "ACTIVE" | "PAUSED" | "EXPIRED" | "CANCELLED",
    reason: string
  ): Promise<unknown> {
    const { data } = await apiClient.patch(`/admin/promotions/${promotionId}`, {
      status,
      reason,
    });
    return data;
  },

  async listSupportTickets(): Promise<AdminSupportTicketItem[]> {
    const { data } = await apiClient.get<AdminSupportTicketItem[]>("/admin/support/tickets");
    return data;
  },

  async getSupportTicketDetail(ticketId: number): Promise<AdminSupportTicketDetail> {
    const { data } = await apiClient.get<AdminSupportTicketDetail>(
      `/admin/support/tickets/${ticketId}`
    );
    return data;
  },

  async patchSupportTicket(
    ticketId: number,
    payload: {
      status?: "OPEN" | "ASSIGNED" | "IN_PROGRESS" | "WAITING_FOR_USER" | "RESOLVED" | "CLOSED";
      priority?: "LOW" | "NORMAL" | "HIGH" | "URGENT";
      assigned_agent_id?: number;
    }
  ): Promise<unknown> {
    const { data } = await apiClient.patch(`/admin/support/tickets/${ticketId}`, payload);
    return data;
  },

  async replySupportTicket(ticketId: number, message: string): Promise<unknown> {
    const { data } = await apiClient.post(`/admin/support/tickets/${ticketId}/reply`, {
      message,
    });
    return data;
  },

  async addInternalNote(ticketId: number, message: string): Promise<unknown> {
    const { data } = await apiClient.post(`/admin/support/tickets/${ticketId}/internal-note`, {
      message,
    });
    return data;
  },

  async listDeliveryLogs(): Promise<AdminDeliveryLogItem[]> {
    const { data } = await apiClient.get<AdminDeliveryLogItem[]>(
      "/admin/notifications/delivery-logs"
    );
    return data;
  },

  async listAuditLogs(): Promise<AdminAuditLogItem[]> {
    const { data } = await apiClient.get<AdminAuditLogItem[]>("/admin/audit-logs");
    return data;
  },

  async getRoles(): Promise<{ roles: AdminRoleItem[]; permissions: string[] }> {
    const { data } = await apiClient.get<{ roles: AdminRoleItem[]; permissions: string[] }>(
      "/admin/roles"
    );
    return data;
  },

  async assignRole(
    userId: number,
    roleCode: string,
    reason: string
  ): Promise<{ user_id: number; role_code: string }> {
    const { data } = await apiClient.post<{ user_id: number; role_code: string }>(
      "/admin/roles/assign",
      { user_id: userId, role_code: roleCode, reason }
    );
    return data;
  },

  async getSettings(): Promise<AdminSettingsResponse> {
    const { data } = await apiClient.get<AdminSettingsResponse>("/admin/settings");
    return data;
  },

  async patchFeatureFlag(
    flagKey: string,
    isEnabled: boolean,
    reason: string
  ): Promise<{ flag_key: string; is_enabled: boolean }> {
    const { data } = await apiClient.patch<{ flag_key: string; is_enabled: boolean }>(
      "/admin/settings",
      { flag_key: flagKey, is_enabled: isEnabled, reason }
    );
    return data;
  },

  async exportReport(reportType: "TRADES" | "AUDIT" | "WITHDRAWALS" | "DEPOSITS"): Promise<string> {
    const { data } = await apiClient.post<string>(
      `/admin/reports/export?report_type=${reportType}`,
      undefined,
      { responseType: "text" as never }
    );
    return data;
  },

  async getComplianceGates(): Promise<AdminComplianceGatesResponse> {
    const { data } = await apiClient.get<AdminComplianceGatesResponse>("/admin/compliance/gates");
    return data;
  },
};
