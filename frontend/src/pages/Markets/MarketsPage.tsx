import { useQuery, useQueryClient } from "@tanstack/react-query";
import { motion } from "framer-motion";
import {
  AlertTriangle,
  ArrowUpDown,
  Bookmark,
  ChevronLeft,
  ChevronRight,
  LayoutGrid,
  List,
  Search,
  Star,
  X,
} from "lucide-react";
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
import {
  useAssets,
  useCategories,
  useMarketFeedStatus,
} from "../../features/markets/useMarkets";
import { useDebouncedValue } from "../../features/terminal/hooks/useTerminalData";
import { useTerminalStore } from "../../features/terminal/stores/useTerminalStore";
import { extractApiErrorMessage } from "../../services/apiClient";
import { marketService } from "../../services/marketService";
import type {
  Asset,
  MarketAvailabilityFilter,
  MarketSortOption,
  MarketType,
} from "../../types/market";

export function MarketsPage() {
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const openAssetTab = useTerminalStore((s) => s.openAssetTab);

  const [search, setSearch] = useState("");
  const debouncedSearch = useDebouncedValue(search, 220);
  const [category, setCategory] = useState<string>("");
  const [marketType, setMarketType] = useState<"" | MarketType>("");
  const [availability, setAvailability] = useState<MarketAvailabilityFilter>("ALL");
  const [favoritesOnly, setFavoritesOnly] = useState(false);
  const [sortBy, setSortBy] = useState<MarketSortOption>("default");
  const [viewMode, setViewMode] = useState<"grid" | "list">("grid");
  const [page, setPage] = useState(1);
  const [selectedAssetDetail, setSelectedAssetDetail] = useState<Asset | null>(null);

  const categoriesQuery = useCategories();
  const statusQuery = useMarketFeedStatus();
  const assetsQuery = useAssets({
    category: category || undefined,
    market_type: marketType || undefined,
    availability: availability !== "ALL" ? availability : undefined,
    favorites_only: favoritesOnly || undefined,
    search: debouncedSearch.trim() || undefined,
    sort_by: sortBy,
    page,
    page_size: 24,
  });

  const favoritesQuery = useQuery({
    queryKey: ["market-favorites"],
    queryFn: () => marketService.listFavorites(),
    retry: false,
  });

  const favoriteIds = useMemo(
    () => favoritesQuery.data ?? [],
    [favoritesQuery.data]
  );

  const handleToggleFavorite = async (assetId: number) => {
    try {
      const updated = favoriteIds.includes(assetId)
        ? await marketService.removeFavorite(assetId)
        : await marketService.addFavorite(assetId);
      queryClient.setQueryData(["market-favorites"], updated);
      queryClient.invalidateQueries({ queryKey: ["market-favorite-details"] });
    } catch {
      // ignore if unauthorized in public/test preview context
    }
  };

  const handleOpenTrade = (asset: Asset) => {
    openAssetTab(asset);
    navigate(ROUTES.TRADE);
  };

  const resetFilters = () => {
    setSearch("");
    setCategory("");
    setMarketType("");
    setAvailability("ALL");
    setFavoritesOnly(false);
    setSortBy("default");
    setPage(1);
  };

  const feedSummary = statusQuery.data;
  const items = assetsQuery.data?.items ?? [];
  const total = assetsQuery.data?.total ?? 0;
  const totalPages = assetsQuery.data?.total_pages ?? 1;

  const latestUpdateTimestamp = useMemo(() => {
    const timestamps = items
      .map((i) => i.last_data_update_at)
      .filter((t): t is string => Boolean(t));
    if (timestamps.length > 0) {
      const sorted = timestamps.sort();
      return sorted[sorted.length - 1] ?? null;
    }
    return feedSummary?.last_updated_at ?? null;
  }, [items, feedSummary]);

  return (
    <div className="space-y-5">
      <PageHeader
        title="Asset Explorer"
        subtitle="Explore Forex, Crypto, Commodities, Stocks, and Indices across strictly isolated LIVE and OTC feeds."
        badge={
          <StatusBadge
            label={
              feedSummary?.live_available
                ? "LIVE FEED ONLINE"
                : "PROVIDERS AWAITING CONFIG"
            }
            variant={feedSummary?.live_available ? "success" : "gold"}
          />
        }
        actions={
          <Link
            to={ROUTES.WATCHLIST}
            className="inline-flex items-center gap-2 rounded-lg border border-gold/35 bg-gold/10 px-3.5 py-2 text-xs font-semibold text-champagne transition hover:bg-gold/20"
          >
            <Bookmark className="h-3.5 w-3.5" />
            <span>Watchlist ({favoriteIds.length})</span>
          </Link>
        }
      />

      {/* Prominent LIVE / OTC Market Selector + Status Strip */}
      <div className="flex flex-col gap-3 rounded-xl border border-borderSubtle bg-obsidianPanel p-4 lg:flex-row lg:items-center lg:justify-between">
        <div
          role="tablist"
          aria-label="Market mode selector"
          className="inline-flex rounded-xl border border-borderSubtle bg-obsidian p-1"
        >
          {(
            [
              { value: "", label: "All Markets" },
              { value: "LIVE", label: "LIVE" },
              { value: "OTC", label: "OTC" },
            ] as const
          ).map((mode) => {
            const active = marketType === mode.value;
            return (
              <button
                key={mode.label}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => {
                  setMarketType(mode.value);
                  setPage(1);
                }}
                className={`rounded-lg px-4 py-1.5 text-xs font-semibold transition-all duration-200 ${
                  active
                    ? mode.value === "OTC"
                      ? "bg-amber-500/20 text-champagne ring-1 ring-amber-400/40"
                      : mode.value === "LIVE"
                      ? "bg-[#20C997]/20 text-[#20C997] ring-1 ring-[#20C997]/40"
                      : "bg-gradient-to-r from-gold to-champagne text-[#050505]"
                    : "text-textSecondary hover:text-white"
                }`}
              >
                {mode.label}
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center gap-3 text-xs text-textSecondary">
          <span>
            Last updated:{" "}
            <strong className="font-mono text-zinc-200">
              {latestUpdateTimestamp
                ? new Date(latestUpdateTimestamp).toLocaleTimeString()
                : "No sync yet"}
            </strong>
          </span>
          <span className="hidden h-3 w-px bg-borderSubtle sm:inline-block" />
          <span>
            Showing <strong className="text-white">{items.length}</strong> of{" "}
            <strong className="text-white">{total}</strong> instruments
          </span>
        </div>
      </div>

      {/* Honest OTC Unavailable Banner */}
      {marketType === "OTC" && !feedSummary?.otc_available && (
        <motion.div
          initial={{ opacity: 0, y: -4 }}
          animate={{ opacity: 1, y: 0 }}
          className="flex items-start gap-3 rounded-xl border border-amber-500/35 bg-amber-500/10 p-4 text-xs text-amber-200"
        >
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
          <div>
            <p className="font-semibold text-amber-100">
              Authorized OTC Provider Unavailable
            </p>
            <p className="mt-0.5 text-amber-200/85">
              OTC instruments are displayed from the separate OTC catalog with trading
              and pricing disabled. LIVE quotes and random movements are never
              substituted for OTC.
            </p>
          </div>
        </motion.div>
      )}

      {/* Category Navigation Pills */}
      <div
        role="tablist"
        aria-label="Asset categories"
        className="flex items-center gap-2 overflow-x-auto pb-1"
      >
        <button
          type="button"
          role="tab"
          aria-selected={category === ""}
          onClick={() => {
            setCategory("");
            setPage(1);
          }}
          className={`shrink-0 rounded-lg border px-3.5 py-2 text-xs font-semibold transition-all duration-200 ${
            category === ""
              ? "border-gold/60 bg-gradient-to-r from-gold to-champagne text-[#050505]"
              : "border-borderSubtle bg-obsidianPanel text-zinc-300 hover:border-gold/40 hover:text-white"
          }`}
        >
          All Assets
        </button>

        {categoriesQuery.data?.map((cat) => {
          const active = category === cat.code;
          return (
            <button
              key={cat.id}
              type="button"
              role="tab"
              aria-selected={active}
              onClick={() => {
                setCategory(cat.code);
                setPage(1);
              }}
              className={`shrink-0 rounded-lg border px-3.5 py-2 text-xs font-semibold transition-all duration-200 ${
                active
                  ? "border-gold/60 bg-gradient-to-r from-gold to-champagne text-[#050505]"
                  : "border-borderSubtle bg-obsidianPanel text-zinc-300 hover:border-gold/40 hover:text-white"
              }`}
            >
              {cat.name}
            </button>
          );
        })}
      </div>

      {/* Global Search, Filters & Sorting Controls */}
      <div className="flex flex-col gap-3 rounded-xl border border-borderSubtle bg-obsidianPanel p-4 lg:flex-row lg:items-center lg:justify-between">
        <div className="relative w-full lg:max-w-sm">
          <Search className="pointer-events-none absolute left-3 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-textSecondary" />
          <input
            type="search"
            aria-label="Search assets"
            placeholder="Search symbol, Bitcoin, Gold, Apple, NASDAQ..."
            value={search}
            onChange={(e) => {
              setSearch(e.target.value);
              setPage(1);
            }}
            className="w-full rounded-lg border border-borderSubtle bg-obsidian py-2 pl-9 pr-8 text-xs text-white placeholder:text-textSecondary focus:border-gold/50 focus:outline-none"
          />
          {search && (
            <button
              type="button"
              aria-label="Clear search"
              onClick={() => {
                setSearch("");
                setPage(1);
              }}
              className="absolute right-2.5 top-1/2 -translate-y-1/2 rounded p-0.5 text-textSecondary hover:text-white"
            >
              <X className="h-3.5 w-3.5" />
            </button>
          )}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Availability filter"
            value={availability}
            onChange={(e) => {
              setAvailability(e.target.value as MarketAvailabilityFilter);
              setPage(1);
            }}
            className="rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-xs text-white focus:border-gold/50 focus:outline-none"
          >
            <option value="ALL">All Statuses</option>
            <option value="AVAILABLE">Available / Tradable</option>
            <option value="UNAVAILABLE">Unavailable Only</option>
          </select>

          <button
            type="button"
            aria-pressed={favoritesOnly}
            onClick={() => {
              setFavoritesOnly((v) => !v);
              setPage(1);
            }}
            className={`inline-flex items-center gap-1.5 rounded-lg border px-3 py-2 text-xs font-medium transition ${
              favoritesOnly
                ? "border-gold/50 bg-gold/15 text-champagne"
                : "border-borderSubtle bg-obsidian text-zinc-300 hover:border-gold/35 hover:text-white"
            }`}
          >
            <Star className={`h-3.5 w-3.5 ${favoritesOnly ? "fill-current" : ""}`} />
            <span>Favorites</span>
          </button>

          <div className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidian px-2.5 py-1.5">
            <ArrowUpDown className="h-3.5 w-3.5 text-textSecondary" />
            <select
              aria-label="Sort assets"
              value={sortBy}
              onChange={(e) => {
                setSortBy(e.target.value as MarketSortOption);
                setPage(1);
              }}
              className="bg-obsidian text-xs text-white focus:outline-none"
            >
              <option value="default">Default Order</option>
              <option value="alphabetical">Symbol (A–Z)</option>
              <option value="name">Asset Name (A–Z)</option>
              <option value="gain">Top Gainers (%)</option>
              <option value="loss">Top Losers (%)</option>
              <option value="recent">Recently Updated</option>
            </select>
          </div>

          <div className="inline-flex rounded-lg border border-borderSubtle bg-obsidian p-0.5">
            <button
              type="button"
              aria-label="Grid view"
              onClick={() => setViewMode("grid")}
              className={`rounded-md p-1.5 ${
                viewMode === "grid"
                  ? "bg-gold/15 text-champagne"
                  : "text-textSecondary hover:text-white"
              }`}
            >
              <LayoutGrid className="h-3.5 w-3.5" />
            </button>
            <button
              type="button"
              aria-label="List view"
              onClick={() => setViewMode("list")}
              className={`rounded-md p-1.5 ${
                viewMode === "list"
                  ? "bg-gold/15 text-champagne"
                  : "text-textSecondary hover:text-white"
              }`}
            >
              <List className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      </div>

      {/* Loading / Error / Empty / Catalog */}
      {assetsQuery.isLoading && (
        <div className="rounded-xl border border-borderSubtle bg-obsidianCard p-5">
          <LoadingSkeleton lines={6} />
        </div>
      )}

      {assetsQuery.isError && (
        <ErrorState
          title="Unable to load markets"
          message={extractApiErrorMessage(assetsQuery.error)}
          onRetry={() => assetsQuery.refetch()}
        />
      )}

      {!assetsQuery.isLoading &&
        !assetsQuery.isError &&
        assetsQuery.data &&
        items.length === 0 && (
          <EmptyState
            title="No matching instruments"
            description="No instruments match your current search query or market filters."
            icon={<Star className="h-5 w-5" />}
            action={
              <button
                type="button"
                onClick={resetFilters}
                className="rounded-lg border border-gold/40 bg-gold/10 px-4 py-2 text-xs font-semibold text-champagne hover:bg-gold/20"
              >
                Reset Filters
              </button>
            }
          />
        )}

      {!assetsQuery.isLoading &&
        !assetsQuery.isError &&
        items.length > 0 &&
        viewMode === "grid" && (
          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-3">
            {items.map((asset) => (
              <AssetCard
                key={`${asset.id}-${asset.market_type}`}
                asset={asset}
                highlightQuery={debouncedSearch}
                isFavorite={favoriteIds.includes(asset.id)}
                onToggleFavorite={handleToggleFavorite}
                onSelectDetails={setSelectedAssetDetail}
                onOpenTrade={handleOpenTrade}
              />
            ))}
          </div>
        )}

      {!assetsQuery.isLoading &&
        !assetsQuery.isError &&
        items.length > 0 &&
        viewMode === "list" && (
          <div className="overflow-x-auto rounded-xl border border-borderSubtle bg-obsidianCard">
            <table className="w-full text-left text-xs">
              <thead>
                <tr className="border-b border-borderSubtle bg-obsidianPanel text-textSecondary">
                  <th className="px-4 py-3 font-medium">Instrument</th>
                  <th className="px-4 py-3 font-medium">Category</th>
                  <th className="px-4 py-3 font-medium">Feed</th>
                  <th className="px-4 py-3 font-medium text-right">Price</th>
                  <th className="px-4 py-3 font-medium text-right">Change</th>
                  <th className="px-4 py-3 font-medium text-right">Payout</th>
                  <th className="px-4 py-3 font-medium">Status</th>
                  <th className="px-4 py-3 font-medium text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-borderSubtle/60">
                {items.map((asset) => {
                  const pct =
                    asset.price_change_pct !== null &&
                    asset.price_change_pct !== undefined
                      ? Number(asset.price_change_pct)
                      : null;
                  return (
                    <tr
                      key={`${asset.id}-${asset.market_type}`}
                      className="transition hover:bg-obsidianPanel/60"
                    >
                      <td className="px-4 py-3">
                        <button
                          type="button"
                          onClick={() => setSelectedAssetDetail(asset)}
                          className="text-left hover:underline"
                        >
                          <p className="font-mono font-bold text-white">{asset.symbol}</p>
                          <p className="text-[11px] text-textSecondary">
                            {asset.display_name}
                          </p>
                        </button>
                      </td>
                      <td className="px-4 py-3 text-zinc-300">
                        {asset.category_code}
                        {asset.exchange ? ` · ${asset.exchange}` : ""}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge
                          label={asset.market_type}
                          variant={asset.market_type === "LIVE" ? "success" : "warning"}
                        />
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-white">
                        {asset.latest_price !== null &&
                        asset.latest_price !== undefined
                          ? Number(asset.latest_price).toFixed(asset.price_precision)
                          : "—"}
                      </td>
                      <td
                        className={`px-4 py-3 text-right font-mono font-semibold ${
                          pct === null
                            ? "text-textSecondary"
                            : pct >= 0
                            ? "text-emerald"
                            : "text-crimson"
                        }`}
                      >
                        {pct === null
                          ? "—"
                          : pct >= 0
                          ? `+${pct.toFixed(2)}%`
                          : `${pct.toFixed(2)}%`}
                      </td>
                      <td className="px-4 py-3 text-right font-mono text-champagne">
                        {asset.payout_percentage
                          ? `${Number(asset.payout_percentage).toFixed(0)}%`
                          : "—"}
                      </td>
                      <td className="px-4 py-3">
                        <StatusBadge
                          label={asset.status}
                          variant={asset.is_tradable ? "success" : "danger"}
                        />
                      </td>
                      <td className="px-4 py-3 text-right">
                        <div className="inline-flex items-center gap-1.5">
                          <button
                            type="button"
                            aria-label={`Favorite ${asset.symbol}`}
                            onClick={() => handleToggleFavorite(asset.id)}
                            className={`rounded-lg border p-1.5 ${
                              favoriteIds.includes(asset.id)
                                ? "border-gold/45 bg-gold/15 text-champagne"
                                : "border-borderSubtle text-textSecondary hover:text-white"
                            }`}
                          >
                            <Star
                              className={`h-3.5 w-3.5 ${
                                favoriteIds.includes(asset.id) ? "fill-current" : ""
                              }`}
                            />
                          </button>
                          <button
                            type="button"
                            onClick={() => handleOpenTrade(asset)}
                            className="rounded-lg border border-gold/35 bg-gold/10 px-2.5 py-1 text-xs font-semibold text-champagne hover:bg-gold/20"
                          >
                            Trade
                          </button>
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}

      {totalPages > 1 && (
        <div className="flex items-center justify-between rounded-xl border border-borderSubtle bg-obsidianPanel px-4 py-3 text-xs text-textSecondary">
          <span>
            Page <strong className="text-white">{page}</strong> of{" "}
            <strong className="text-white">{totalPages}</strong>
          </span>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={page <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-borderSubtle bg-obsidian px-3 py-1.5 text-white hover:border-gold/40 disabled:opacity-40"
            >
              <ChevronLeft className="h-3.5 w-3.5" />
              <span>Previous</span>
            </button>
            <button
              type="button"
              disabled={page >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="inline-flex items-center gap-1 rounded-lg border border-borderSubtle bg-obsidian px-3 py-1.5 text-white hover:border-gold/40 disabled:opacity-40"
            >
              <span>Next</span>
              <ChevronRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </div>
      )}

      <AssetDetailsModal
        asset={selectedAssetDetail}
        isFavorite={
          selectedAssetDetail ? favoriteIds.includes(selectedAssetDetail.id) : false
        }
        onClose={() => setSelectedAssetDetail(null)}
        onToggleFavorite={handleToggleFavorite}
        onOpenTrade={handleOpenTrade}
      />
    </div>
  );
}
