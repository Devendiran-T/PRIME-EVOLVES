import { ChevronLeft, ChevronRight, X } from "lucide-react";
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
import { AssetList } from "./AssetList";
import { AssetSearch } from "./AssetSearch";

interface AssetSidebarProps {
  onAssetSelect: (asset: Asset) => void;
}

export function AssetSidebar({ onAssetSelect }: AssetSidebarProps) {
  const {
    selectedAssetId,
    recentAssets,
    searchQuery,
    selectedCategoryCode,
    marketFilter,
    assetSidebarCollapsed,
    mobileAssetDrawerOpen,
    setSearchQuery,
    setSelectedCategoryCode,
    setMarketFilter,
    setAssetSidebarCollapsed,
    setMobileAssetDrawerOpen,
  } = useTerminalStore();

  const debouncedSearch = useDebouncedValue(searchQuery, 200);
  const categoriesQuery = useTerminalCategories();
  const assetsQuery = useTerminalAssets({
    category:
      selectedCategoryCode !== "ALL" &&
      selectedCategoryCode !== "FAVORITES" &&
      selectedCategoryCode !== "RECENT"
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
    if (selectedCategoryCode === "RECENT") {
      const orderMap = new Map(recentAssets.map((r, idx) => [r.assetId, idx]));
      return items
        .filter((a) => orderMap.has(a.id))
        .sort((a, b) => (orderMap.get(a.id) ?? 0) - (orderMap.get(b.id) ?? 0));
    }
    return items;
  }, [assetsQuery.data, selectedCategoryCode, favoriteIds, recentAssets]);

  const handleSelect = (asset: Asset) => {
    onAssetSelect(asset);
    setMobileAssetDrawerOpen(false);
  };

  const sidebarBody = (
    <div className="flex h-full flex-col gap-3 p-3">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-300">
          Markets
        </span>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={() => setAssetSidebarCollapsed(true)}
            aria-label="Collapse asset panel"
            className="hidden rounded p-1 text-slate-400 hover:bg-elevated hover:text-white lg:inline-flex"
          >
            <ChevronLeft className="h-4 w-4" />
          </button>
          <button
            type="button"
            onClick={() => setMobileAssetDrawerOpen(false)}
            aria-label="Close asset drawer"
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white lg:hidden"
          >
            <X className="h-4 w-4" />
          </button>
        </div>
      </div>

      <AssetSearch value={searchQuery} onChange={setSearchQuery} />

      <AssetCategoryTabs
        categories={categoriesQuery.data ?? []}
        selectedCategoryCode={selectedCategoryCode}
        onSelectCategory={setSelectedCategoryCode}
        marketFilter={marketFilter}
        onSelectMarketFilter={setMarketFilter}
      />

      <div className="min-h-0 flex-1 overflow-y-auto">
        <AssetList
          assets={visibleAssets}
          selectedAssetId={selectedAssetId}
          favoriteIds={favoriteIds}
          isLoading={assetsQuery.isLoading}
          errorMessage={
            assetsQuery.isError ? extractApiErrorMessage(assetsQuery.error) : null
          }
          onSelect={handleSelect}
          onToggleFavorite={toggleFavorite}
        />
      </div>
    </div>
  );

  return (
    <>
      {/* Desktop / Tablet Sidebar */}
      {assetSidebarCollapsed ? (
        <aside
          aria-label="Asset selection panel"
          className="hidden w-9 shrink-0 flex-col items-center border-r border-[#292929] bg-[#101010] py-3 lg:flex"
        >
          <button
            type="button"
            onClick={() => setAssetSidebarCollapsed(false)}
            aria-label="Expand asset panel"
            className="rounded-lg p-1.5 text-[#A3A3A3] transition-colors hover:bg-[#151515] hover:text-champagne"
          >
            <ChevronRight className="h-4 w-4" />
          </button>
        </aside>
      ) : (
        <aside
          aria-label="Asset selection panel"
          className="hidden w-72 shrink-0 border-r border-[#292929] bg-[#101010] lg:block"
        >
          {sidebarBody}
        </aside>
      )}

      {/* Mobile Drawer */}
      {mobileAssetDrawerOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-black/75 backdrop-blur-sm"
            onClick={() => setMobileAssetDrawerOpen(false)}
          />
          <aside
            aria-label="Mobile asset drawer"
            className="relative z-10 h-full w-80 max-w-[85vw] border-r border-[#292929] bg-[#101010]"
          >
            {sidebarBody}
          </aside>
        </div>
      )}
    </>
  );
}
