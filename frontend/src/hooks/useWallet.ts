import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useRef } from "react";
import { API_BASE_URL } from "../services/apiClient";
import { walletService } from "../services/walletService";
import { useAuthStore } from "../stores/useAuthStore";
import type { AnalyticsRange } from "../types/wallet";

function getWsWalletUrl(userId: number, token: string): string {
  const configuredWs = import.meta.env.VITE_WS_BASE_URL;
  if (configuredWs) {
    return `${configuredWs.replace(/\/$/, "")}/ws/wallet/${userId}?token=${encodeURIComponent(token)}`;
  }
  if (API_BASE_URL.startsWith("http")) {
    const base = API_BASE_URL.replace(/\/api\/v1\/?$/, "");
    const wsBase = base.replace(/^http/, "ws");
    return `${wsBase}/ws/wallet/${userId}?token=${encodeURIComponent(token)}`;
  }
  const protocol =
    typeof window !== "undefined" && window.location.protocol === "https:"
      ? "wss:"
      : "ws:";
  const host =
    typeof window !== "undefined" && window.location.host
      ? window.location.host
      : "localhost:5173";
  return `${protocol}//${host}/ws/wallet/${userId}?token=${encodeURIComponent(token)}`;
}

export function useWallet(accountId?: number) {
  const queryClient = useQueryClient();
  const { user, accessToken } = useAuthStore();
  const wsRef = useRef<WebSocket | null>(null);

  const summaryQuery = useQuery({
    queryKey: ["wallet-summary", accountId ?? "default"],
    queryFn: () => walletService.getSummary(accountId),
    staleTime: 10_000,
    retry: false,
  });

  const resetMutation = useMutation({
    mutationFn: (reason: string) =>
      walletService.resetDemoBalance(reason, accountId),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ["wallet-summary"] });
      queryClient.invalidateQueries({ queryKey: ["wallet-transactions"] });
      queryClient.invalidateQueries({ queryKey: ["wallet-analytics"] });
      queryClient.invalidateQueries({ queryKey: ["active-account"] });
    },
  });

  useEffect(() => {
    if (!user?.id || !accessToken) return;

    let closedByUser = false;
    let reconnectTimer: number | undefined;

    const connect = () => {
      try {
        const ws = new WebSocket(getWsWalletUrl(user.id, accessToken));
        wsRef.current = ws;

        ws.onopen = () => {
          queryClient.invalidateQueries({ queryKey: ["wallet-summary"] });
        };

        ws.onmessage = () => {
          queryClient.invalidateQueries({ queryKey: ["wallet-summary"] });
          queryClient.invalidateQueries({ queryKey: ["wallet-transactions"] });
          queryClient.invalidateQueries({ queryKey: ["wallet-analytics"] });
        };

        ws.onclose = () => {
          if (!closedByUser) {
            reconnectTimer = window.setTimeout(connect, 4000);
          }
        };
      } catch {
        // Silent reconnect fallback
      }
    };

    connect();

    return () => {
      closedByUser = true;
      if (reconnectTimer) window.clearTimeout(reconnectTimer);
      wsRef.current?.close();
    };
  }, [user?.id, accessToken, queryClient]);

  return {
    summaryQuery,
    resetMutation,
    refresh: () => {
      queryClient.invalidateQueries({ queryKey: ["wallet-summary"] });
      queryClient.invalidateQueries({ queryKey: ["wallet-transactions"] });
      queryClient.invalidateQueries({ queryKey: ["wallet-analytics"] });
    },
  };
}

export function useWalletAnalytics(
  range: AnalyticsRange,
  accountId?: number
) {
  return useQuery({
    queryKey: ["wallet-analytics", range, accountId ?? "default"],
    queryFn: () => walletService.getAnalytics(range, accountId),
    staleTime: 15_000,
    retry: false,
  });
}
