import { apiClient } from "./apiClient";
import type { HealthResponse } from "../types/health";

export const healthService = {
  async getSystemHealth(): Promise<HealthResponse> {
    const { data } = await apiClient.get<HealthResponse>("/health");
    return data;
  },
};
