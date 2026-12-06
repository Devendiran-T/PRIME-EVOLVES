import { apiClient } from "./apiClient";
import type { ProviderStatus } from "../types/market";

export const providerService = {
  async listStatuses(): Promise<ProviderStatus[]> {
    const { data } = await apiClient.get<ProviderStatus[]>("/providers/status");
    return data;
  },
};
