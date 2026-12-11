import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useEffect, useState } from "react";
import { accountService } from "../../../services/accountService";
import { marketService } from "../../../services/marketService";
import { providerService } from "../../../services/providerService";
import type { MarketType } from "../../../types/market";
import type { MarketConnectionStatus } from "../types/terminal";

export function useDebouncedValue<T>(value: T, delayMs = 250): T {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const timer = window.setTimeout(() => setDebounced(value), delayMs);
    return () => window.clearTimeout(timer);
  }, [value, delayMs]);
  return debounced;
}

export function useTerminalCategories() {
  return useQuery({
    queryKey: ["terminal-categories"],
    queryFn: () => marketService.listCategories(),
    staleTime: 60000,
  });
}

export function useTerminalAssets(params: {
  category?: string;
  market_type?: "LIVE" | "OTC";
  search?: string;
}) {
  return useQuery({
    queryKey: ["terminal-assets", params],
    queryFn: () => marketService.listAssets(params),
    staleTime: 15000,
    refetchOnWindowFocus: false,
  });
}

export function useTerminalAssetDetail(assetId: number | null) {
  return useQuery({
    queryKey: ["terminal-asset-detail", assetId],
    queryFn: () => marketService.getAssetDetail(assetId!),
    enabled: assetId !== null && assetId > 0,
    staleTime: 15000,
    refetchOnWindowFocus: false,
  });
}

export function useFavorites() {
  const queryClient = useQueryClient();

  const favoritesQuery = useQuery({
    queryKey: ["market-favorites"],
    queryFn: () => marketService.listFavorites(),
    staleTime: 30000,
    retry: false,
  });

  const addMutation = useMutation({
    mutationFn: (assetId: number) => marketService.addFavorite(assetId),
    onSuccess: (updated) => {
      queryClient.setQueryData(["market-favorites"], updated);
    },
  });

  const removeMutation = useMutation({
    mutationFn: (assetId: number) => marketService.removeFavorite(assetId),
    onSuccess: (updated) => {
      queryClient.setQueryData(["market-favorites"], updated);
    },
  });

  return {
    favoriteIds: favoritesQuery.data ?? [],
    isLoading: favoritesQuery.isLoading,
    toggleFavorite: (assetId: number) => {
      const current = favoritesQuery.data ?? [];
      if (current.includes(assetId)) {
        removeMutation.mutate(assetId);
      } else {
        addMutation.mutate(assetId);
      }
    },
  };
}

export function useProviderStatuses() {
  return useQuery({
    queryKey: ["provider-statuses"],
    queryFn: () => providerService.listStatuses(),
    refetchInterval: 30000,
  });
}

export function useActiveAccountQuery() {
  return useQuery({
    queryKey: ["active-account"],
    queryFn: () => accountService.getActiveAccount(),
    retry: false,
  });
}

export function useAssetQuote(
  assetId: number | null,
  marketType: MarketType | undefined
) {
  return useQuery({
    queryKey: ["asset-quote", assetId, marketType],
    queryFn: () => marketService.getAssetQuote(assetId!, marketType),
    enabled: assetId !== null && assetId > 0,
    staleTime: 3000,
    refetchInterval: 5000,
    refetchOnWindowFocus: false,
    retry: false,
  });
}

export function useAssetCandles(
  assetId: number | null,
  timeframe: string,
  marketType: MarketType | undefined
) {
  return useQuery({
    queryKey: ["asset-candles", assetId, timeframe, marketType],
    queryFn: () =>
      marketService.getAssetCandles(assetId!, timeframe, marketType, 120),
    enabled: assetId !== null && assetId > 0,
    staleTime: 10000,
    refetchInterval: 15000,
    refetchOnWindowFocus: false,
    retry: false,
  });
}

export function deriveConnectionStatus(
  providerCode: string | null | undefined,
  statuses: { code: string; connected: boolean; status: string }[] | undefined,
  isFetching: boolean
): MarketConnectionStatus {
  if (isFetching) return "connecting";
  if (!providerCode || !statuses) return "unavailable";
  const match = statuses.find((s) => s.code === providerCode);
  if (!match) return "unavailable";
  if (match.connected && match.status === "CONNECTED") return "connected";
  if (match.status === "UNAVAILABLE") return "unavailable";
  if (match.status === "DELAYED") return "delayed";
  return "disconnected";
}
