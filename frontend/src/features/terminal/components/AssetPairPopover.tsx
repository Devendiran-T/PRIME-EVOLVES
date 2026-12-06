import { Star, X } from "lucide-react";
import { useMemo } from "react";
import { extractApiErrorMessage } from "../../../services/apiClient";
import type { Asset } from "../../../types/market";
import {
  useDebouncedValue,
  useFavorites,
  useTerminalAssets,
  useTerminalCategories,
} from "../hooks/useTerminalData";
import { useTerminalStore } from "../stores/useTerminalStore";
import { AssetCategoryTabs } from "./AssetCategoryTabs";
import { AssetSearch } from "./AssetSearch";

interface AssetPairPopoverProps {
  open: boolean;
  onClose: () => void;
  onAssetSelect: (asset: Asset) => void;
}

export function AssetPairPopover({
  open,
  onClose,
  onAssetSelect,
}: AssetPairPopoverProps) {
  const {
    selectedAssetId,
    searchQuery,
    selectedCategoryCode,
    marketFilter,
    setSearchQuery,
    setSelectedCategoryCode,
    setMarketFilter,
  } = useTerminalStore();

  const debouncedSearch = useDebouncedValue(searchQuery, 150);
  const categoriesQuery = useTerminalCategories();
  const assetsQuery = useTerminalAssets({
    category:
      selectedCategoryCode !== "ALL" && selectedCategoryCode !== "FAVORITES"
        ? selectedCategoryCode
        : undefined,
    market_type: marketFilter !== "ALL" ? marketFilter : undefined,
    search: debouncedSearch || undefined,
  });
  const { favoriteIds, toggleFavorite } = useFavorites();

  const visibleAssets = useMemo(() => {
    const items = assetsQuery.data?.items ?? [];
    if (selectedCategoryCode === "FAVORITES") {
      return items.filter((a) => favoriteIds.includes(a.id));
    }
    return items;
  }, [assetsQuery.data, selectedCategoryCode, favoriteIds]);

  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-start justify-start bg-black/45 p-3 pt-16 backdrop-blur-[2px] sm:pl-20">
      <div
        className="fixed inset-0"
        onClick={onClose}
        aria-hidden="true"
      />
      <div
        role="dialog"
        aria-label="Select trade pair"
        className="relative z-10 flex max-h-[78vh] w-full max-w-xl flex-col overflow-hidden rounded-2xl border border-gold/30 bg-[#101010] shadow-[0_24px_70px_rgba(0,0,0,0.9)]"
      >
        <div className="flex items-center justify-between border-b border-[#292929] px-4 py-3">
          <div>
            <h2 className="text-sm font-bold text-white">Select trade pair</h2>
            <p className="text-[11px] text-[#A3A3A3]">
              LIVE and OTC market feeds are strictly isolated
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close pair selector"
            className="rounded-lg p-1 text-zinc-400 hover:bg-[#151515] hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="space-y-3 border-b border-[#292929] p-4">
          <AssetCategoryTabs
            categories={categoriesQuery.data ?? []}
            selectedCategoryCode={selectedCategoryCode}
            onSelectCategory={setSelectedCategoryCode}
            marketFilter={marketFilter}
            onSelectMarketFilter={setMarketFilter}
          />
          <AssetSearch value={searchQuery} onChange={setSearchQuery} />
        </div>

        <div className="min-h-0 flex-1 overflow-y-auto p-2">
          {assetsQuery.isLoading ? (
            <div className="space-y-2 p-2">
              {[1, 2, 3, 4].map((i) => (
                <div
                  key={i}
                  className="h-10 animate-pulse rounded-xl bg-[#151515]"
                />
              ))}
            </div>
          ) : assetsQuery.isError ? (
            <div className="p-4 text-xs text-[#F05D5E]">
              {extractApiErrorMessage(assetsQuery.error)}
            </div>
          ) : visibleAssets.length === 0 ? (
            <div className="p-6 text-center text-xs text-[#A3A3A3]">
              No matching instruments found for this filter.
            </div>
          ) : (
            <table className="w-full text-left text-xs">
              <thead className="sticky top-0 bg-[#101010] text-[10px] uppercase tracking-wider text-[#A3A3A3]">
                <tr className="border-b border-[#292929]">
                  <th className="px-3 py-2">Name</th>
                  <th className="px-3 py-2">Mode</th>
                  <th className="px-3 py-2 text-right">Profit 1+ min</th>
                  <th className="px-3 py-2 text-right">Fav</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#292929]/50">
                {visibleAssets.map((asset) => {
                  const selected = asset.id === selectedAssetId;
                  const fav = favoriteIds.includes(asset.id);
                  return (
                    <tr
                      key={asset.id}
                      onClick={() => {
                        onAssetSelect(asset);
                        onClose();
                      }}
                      className={`cursor-pointer transition-colors ${
                        selected
                          ? "bg-gold/15 text-white"
                          : "hover:bg-[#151515]"
                      }`}
                    >
                      <td className="px-3 py-2.5">
                        <div className="font-mono font-semibold text-white">
                          {asset.symbol}
                        </div>
                        <div className="text-[10px] text-[#A3A3A3]">
                          {asset.display_name}
                        </div>
                      </td>
                      <td className="px-3 py-2.5">
                        <span
                          className={`rounded px-1.5 py-0.5 text-[10px] font-bold ${
                            asset.market_type === "OTC"
                              ? "bg-amber-500/20 text-champagne"
                              : "bg-[#20C997]/15 text-[#20C997]"
                          }`}
                        >
                          {asset.market_type}
                        </span>
                      </td>
                      <td className="px-3 py-2.5 text-right font-mono font-semibold text-champagne">
                        {asset.is_tradable && asset.payout_percentage
                          ? `${Number(asset.payout_percentage).toFixed(0)}%`
                          : asset.status}
                      </td>
                      <td className="px-3 py-2.5 text-right">
                        <button
                          type="button"
                          aria-label={
                            fav ? "Remove from favorites" : "Add to favorites"
                          }
                          onClick={(e) => {
                            e.stopPropagation();
                            toggleFavorite(asset.id);
                          }}
                          className="rounded p-1 hover:bg-white/5"
                        >
                          <Star
                            className={`h-3.5 w-3.5 ${
                              fav
                                ? "fill-gold text-gold"
                                : "text-[#A3A3A3]"
                            }`}
                          />
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          )}
        </div>
      </div>
    </div>
  );
}
