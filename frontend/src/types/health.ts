export interface ComponentHealth {
  name: string;
  status: "healthy" | "unhealthy";
  detail: string;
}

export interface HealthResponse {
  status: "healthy" | "degraded" | "unhealthy";
  service: string;
  environment: string;
  timestamp: string;
  real_trading_enabled: boolean;
  components: ComponentHealth[];
}
