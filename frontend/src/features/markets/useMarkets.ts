import { useQuery } from "@tanstack/react-query";
import { marketService, type AssetQueryParams } from "../../services/marketService";

export function useCategories() {
  return useQuery({
    queryKey: ["market-categories"],
    queryFn: () => marketService.listCategories(),
    staleTime: 60000,
  });
}

export function useAssets(params: AssetQueryParams) {
  return useQuery({
    queryKey: ["market-assets", params],
    queryFn: () => marketService.listAssets(params),
    staleTime: 15000,
  });
}
