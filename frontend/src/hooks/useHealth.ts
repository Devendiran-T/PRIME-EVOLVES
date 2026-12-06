import { useQuery } from "@tanstack/react-query";
import { healthService } from "../services/healthService";

export function useHealth() {
  return useQuery({
    queryKey: ["system-health"],
    queryFn: () => healthService.getSystemHealth(),
    retry: 1,
    refetchInterval: 30000,
  });
}
