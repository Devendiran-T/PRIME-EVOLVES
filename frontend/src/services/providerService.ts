import { apiClient } from "./apiClient";
import type { ProviderStatus } from "../types/market";

export interface ProviderSummaryRecord {
  id: number;
  code: string;
  name: string;
  category_scope: string;
  market_type: "LIVE" | "OTC";
  status: string;
  is_enabled: boolean;
}

export interface ProviderHealthSummary {
  provider_id: number;
  code: string;
  name: string;
  environment: string;
  market_type: string;
  is_enabled: boolean;
  market_data_status: string;
  execution_status: string;
  supports_execution: boolean;
  supports_paper_orders: boolean;
  latency_ms: number | null;
  error_count: number;
  last_successful_at: string | null;
  last_checked_at: string;
  message: string | null;
}

export interface AuthorizationSafeguards {
  live_market_data_enabled: boolean;
  live_account_enabled: boolean;
  live_execution_enabled: boolean;
  production_provider_approved: boolean;
  jurisdiction_approved: boolean;
  real_trading_enabled: boolean;
  paper_routing_enabled: boolean;
  production_blocked_reason: string;
}

export const providerService = {
  async listStatuses(): Promise<ProviderStatus[]> {
    const { data } = await apiClient.get<ProviderStatus[]>("/providers/status");
    return data;
  },

  async listProviders(): Promise<ProviderSummaryRecord[]> {
    const { data } = await apiClient.get<ProviderSummaryRecord[]>("/providers");
    return data;
  },

  async getProviderHealth(
    providerId: number,
    record = false
  ): Promise<ProviderHealthSummary> {
    const { data } = await apiClient.get<ProviderHealthSummary>(
      `/providers/${providerId}/health`,
      { params: { record } }
    );
    return data;
  },

  async getAuthorizationSafeguards(): Promise<AuthorizationSafeguards> {
    const { data } = await apiClient.get<AuthorizationSafeguards>(
      "/execution/authorization"
    );
    return data;
  },
};
