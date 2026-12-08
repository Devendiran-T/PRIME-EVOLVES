import { useQuery } from "@tanstack/react-query";
import { marketService, type AssetQueryParams } from "../../services/marketService";
import type { MarketType } from "../../types/market";

export function useCategories() {
  return useQuery({
    queryKey: ["market-categories"],
    queryFn: () => marketService.listCategories(),
    staleTime: 60000,
  });
}

export function useAssets(params: AssetQueryParams) {
  const hasSearch = Boolean(params.search && params.search.trim().length > 0);
  return useQuery({
    queryKey: ["market-assets", params],
    queryFn: () => {
      if (hasSearch && !params.favorites_only) {
        const { search, ...rest } = params;
        return marketService.searchAssets(search!.trim(), rest);
      }
      return marketService.listAssets(params);
    },
    staleTime: 15000,
  });
}

export function useMarketFeedStatus() {
  return useQuery({
    queryKey: ["market-feed-status"],
    queryFn: () => marketService.getMarketFeedStatus(),
    staleTime: 20000,
    retry: false,
  });
}

export function useAssetDetail(assetId: number | null) {
  return useQuery({
    queryKey: ["market-asset-detail", assetId],
    queryFn: () => marketService.getAssetDetail(assetId!),
    enabled: assetId !== null && assetId > 0,
    staleTime: 15000,
  });
}

export function useFavoriteDetails(marketType?: MarketType) {
  return useQuery({
    queryKey: ["market-favorite-details", marketType ?? "ALL"],
    queryFn: () => marketService.listFavoriteDetails(marketType),
    retry: false,
  });
}
