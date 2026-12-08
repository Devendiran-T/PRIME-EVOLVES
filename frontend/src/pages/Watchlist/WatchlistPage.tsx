import { useQueryClient } from "@tanstack/react-query";
import { Star } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { AssetCard } from "../../components/common/AssetCard";
import { EmptyState } from "../../components/common/EmptyState";
import { ErrorState } from "../../components/common/ErrorState";
import { LoadingSkeleton } from "../../components/common/LoadingSkeleton";
import { PageHeader } from "../../components/common/PageHeader";
import { StatusBadge } from "../../components/common/StatusBadge";
import { ROUTES } from "../../constants/routes";
import { AssetDetailsModal } from "../../features/markets/components/AssetDetailsModal";
import { useFavoriteDetails } from "../../features/markets/useMarkets";
import { useTerminalStore } from "../../features/terminal/stores/useTerminalStore";
import { extractApiErrorMessage } from "../../services/apiClient";
import { marketService } from "../../services/marketService";
import type { Asset, MarketType } from "../../types/market";

export function WatchlistPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const openAssetTab = useTerminalStore((s) => s.openAssetTab);

  const [marketTab, setMarketTab] = useState<"ALL" | MarketType>("ALL");
  const [selectedAssetDetail, setSelectedAssetDetail] = useState<Asset | null>(null);

  const favoritesQuery = useFavoriteDetails(
    marketTab === "ALL" ? undefined : marketTab
  );

  const favoriteItems = useMemo(
    () => favoritesQuery.data ?? [],
    [favoritesQuery.data]
  );

  const handleToggleFavorite = async (assetId: number) => {
    try {
      const updatedIds = await marketService.removeFavorite(assetId);
      queryClient.setQueryData(["market-favorites"], updatedIds);
      favoritesQuery.refetch();
    } catch {
      // ignore if unauthorized
    }
  };

  const handleReorder = async (index: number, delta: -1 | 1) => {
    const targetIdx = index + delta;
    if (targetIdx < 0 || targetIdx >= favoriteItems.length) {
      return;
    }
    const nextOrder = [...favoriteItems];
    const [moved] = nextOrder.splice(index, 1);
    nextOrder.splice(targetIdx, 0, moved);

    const orderedAssetIds = nextOrder.map((item) => item.asset_id);
    queryClient.setQueryData(
      ["market-favorite-details", marketTab],
      nextOrder
    );

    try {
      const persisted = await marketService.reorderFavorites(
        orderedAssetIds,
        marketTab === "ALL" ? undefined : marketTab
      );
      queryClient.setQueryData(
        ["market-favorite-details", marketTab],
        persisted
      );
      queryClient.invalidateQueries({ queryKey: ["market-favorites"] });
    } catch {
      favoritesQuery.refetch();
    }
  };

  const handleOpenTrade = (asset: Asset) => {
    openAssetTab(asset);
    navigate(ROUTES.TRADE);
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Watchlist"
        subtitle="Your starred instruments persisted separately across LIVE and OTC markets."
        badge={<StatusBadge label={`${favoriteItems.length} SAVED`} variant="gold" />}
        actions={
          <Link
            to={ROUTES.MARKETS}
            className="rounded-lg border border-gold/35 bg-gold/10 px-3.5 py-2 text-xs font-semibold text-champagne hover:bg-gold/20"
          >
            Browse All Markets
          </Link>
        }
      />

      {/* Separate LIVE / OTC Watchlist Tabs */}
      <div
        role="tablist"
        aria-label="Watchlist market feed filter"
        className="inline-flex rounded-xl border border-borderSubtle bg-obsidianPanel p-1"
      >
        {(
          [
            { value: "ALL", label: "All Favorites" },
            { value: "LIVE", label: "LIVE Favorites" },
            { value: "OTC", label: "OTC Favorites" },
          ] as const
        ).map((tab) => {
          const active = marketTab === tab.value;
          return (
            <button
              key={tab.value}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => setMarketTab(tab.value)}
              className={`rounded-lg px-4 py-1.5 text-xs font-semibold transition ${
                active
                  ? "bg-gradient-to-r from-gold to-champagne text-[#050505]"
                  : "text-textSecondary hover:text-white"
              }`}
            >
              {tab.label}
            </button>
          );
        })}
      </div>

      {favoritesQuery.isLoading && (
        <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-5">
          <LoadingSkeleton lines={4} />
        </div>
      )}

      {favoritesQuery.isError && (
        <ErrorState
          title="Unable to load watchlist"
          message={extractApiErrorMessage(favoritesQuery.error)}
          onRetry={() => favoritesQuery.refetch()}
        />
      )}

      {!favoritesQuery.isLoading &&
        !favoritesQuery.isError &&
        favoriteItems.length === 0 && (
          <EmptyState
            title={
              marketTab === "ALL"
                ? "Your watchlist is empty"
                : `No ${marketTab} favorites saved`
            }
            description="Star instruments in Markets or the Trading Terminal to track them quickly here."
            icon={<Star className="h-5 w-5" />}
            action={
              <Link
                to={ROUTES.MARKETS}
                className="inline-flex rounded-lg border border-gold/35 bg-gold/10 px-4 py-2 text-xs font-semibold text-champagne hover:bg-gold/20"
              >
                Explore Markets
              </Link>
            }
          />
        )}

      {!favoritesQuery.isLoading && favoriteItems.length > 0 && (
        <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
          {favoriteItems.map((entry, idx) => (
            <AssetCard
              key={`${entry.asset_id}-${entry.market_type}`}
              asset={entry.asset}
              isFavorite={true}
              onToggleFavorite={handleToggleFavorite}
              onSelectDetails={setSelectedAssetDetail}
              onOpenTrade={handleOpenTrade}
              reorderControls={{
                canMoveUp: idx > 0,
                canMoveDown: idx < favoriteItems.length - 1,
                onMoveUp: () => handleReorder(idx, -1),
                onMoveDown: () => handleReorder(idx, 1),
              }}
            />
          ))}
        </div>
      )}

      <AssetDetailsModal
        asset={selectedAssetDetail}
        isFavorite={
          selectedAssetDetail
            ? favoriteItems.some((i) => i.asset_id === selectedAssetDetail.id)
            : false
        }
        onClose={() => setSelectedAssetDetail(null)}
        onToggleFavorite={handleToggleFavorite}
        onOpenTrade={handleOpenTrade}
      />
    </div>
  );
}
