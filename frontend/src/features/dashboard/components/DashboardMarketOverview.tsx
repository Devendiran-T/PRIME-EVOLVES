import { ArrowUpRight, Star } from "lucide-react";
import { useMemo, useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { Card } from "../../../components/common/Card";
import { EmptyState } from "../../../components/common/EmptyState";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import type { DashboardMarketItem } from "../../../services/dashboardService";
import type { AssetCategory } from "../../../types/market";
import { useTerminalStore } from "../../terminal/stores/useTerminalStore";

interface DashboardMarketOverviewProps {
  categories: AssetCategory[];
  items: DashboardMarketItem[];
  favoriteIds: number[];
  onToggleFavorite: (assetId: number) => void;
}

export function DashboardMarketOverview({
  categories,
  items,
  favoriteIds,
  onToggleFavorite,
}: DashboardMarketOverviewProps) {
  const navigate = useNavigate();
  const setSelectedAssetId = useTerminalStore((s) => s.setSelectedAssetId);
  const [selectedCategory, setSelectedCategory] = useState("ALL");
  const [marketFilter, setMarketFilter] = useState<"ALL" | "LIVE" | "OTC">("ALL");
  const [search, setSearch] = useState("");

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return items.filter((item) => {
      if (selectedCategory !== "ALL" && item.category_code !== selectedCategory) {
        return false;
      }
      if (marketFilter !== "ALL" && item.market_type !== marketFilter) {
        return false;
      }
      if (
        q &&
        !item.symbol.toLowerCase().includes(q) &&
        !item.display_name.toLowerCase().includes(q)
      ) {
        return false;
      }
      return true;
    });
  }, [items, selectedCategory, marketFilter, search]);

  return (
    <Card
      title="Market Overview"
      subtitle="LIVE and OTC feeds remain strictly isolated. Missing feeds display Unavailable."
      actions={
        <Link
          to={ROUTES.MARKETS}
          className="inline-flex items-center gap-1 text-xs font-semibold text-champagne hover:text-gold"
        >
          <span>View All Markets</span>
          <ArrowUpRight className="h-3.5 w-3.5" />
        </Link>
      }
    >
      <div className="mb-4 flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
        <div className="flex flex-wrap gap-1.5">
          <button
            type="button"
            onClick={() => setSelectedCategory("ALL")}
            className={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
              selectedCategory === "ALL"
                ? "border-gold/50 bg-gold/15 text-champagne"
                : "border-borderSubtle bg-obsidianPanel text-textSecondary hover:text-white"
            }`}
          >
            All
          </button>
          {categories.map((c) => (
            <button
              key={c.id}
              type="button"
              onClick={() => setSelectedCategory(c.code)}
              className={`rounded-lg border px-2.5 py-1 text-[11px] font-semibold transition ${
                selectedCategory === c.code
                  ? "border-gold/50 bg-gold/15 text-champagne"
                  : "border-borderSubtle bg-obsidianPanel text-textSecondary hover:text-white"
              }`}
            >
              {c.code}
            </button>
          ))}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-lg border border-borderSubtle bg-obsidian p-0.5 text-[11px]">
            {(["ALL", "LIVE", "OTC"] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setMarketFilter(mode)}
                className={`rounded-md px-2.5 py-1 font-semibold ${
                  marketFilter === mode
                    ? "bg-gold/20 text-champagne"
                    : "text-textSecondary hover:text-white"
                }`}
              >
                {mode}
              </button>
            ))}
          </div>
          <input
            type="search"
            aria-label="Search market overview"
            placeholder="Search symbol..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="rounded-lg border border-borderSubtle bg-obsidian px-3 py-1.5 text-xs text-white placeholder:text-textSecondary focus:border-gold/50 focus:outline-none"
          />
        </div>
      </div>

      {filtered.length === 0 ? (
        <EmptyState
          title="No matching market instruments"
          description="Try clearing filters or selecting another market category."
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-borderSubtle text-textSecondary">
                <th className="py-2 pr-3 font-medium">Instrument</th>
                <th className="py-2 pr-3 font-medium">Type</th>
                <th className="py-2 pr-3 font-medium">Latest Price</th>
                <th className="py-2 pr-3 font-medium">Movement</th>
                <th className="py-2 pr-3 font-medium">Status</th>
                <th className="py-2 text-right font-medium">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-borderSubtle/60">
              {filtered.map((item) => {
                const isFav = favoriteIds.includes(item.id);
                const moveNum =
                  item.movement_pct !== null ? Number(item.movement_pct) : null;
                return (
                  <tr key={item.id} className="hover:bg-obsidianPanel/70">
                    <td className="py-2.5 pr-3">
                      <p className="font-mono font-bold text-white">
                        {item.symbol}
                      </p>
                      <p className="text-[11px] text-textSecondary">
                        {item.display_name}
                        {item.provider_code ? ` · ${item.provider_code}` : ""}
                      </p>
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge
                        label={item.market_type}
                        variant={item.market_type === "LIVE" ? "success" : "warning"}
                      />
                    </td>
                    <td className="py-2.5 pr-3 font-mono text-white">
                      {item.latest_price ? (
                        <div>
                          <span>{Number(item.latest_price).toFixed(5)}</span>
                          {item.quote_timestamp && (
                            <span className="block text-[10px] text-textSecondary">
                              {new Date(item.quote_timestamp).toLocaleTimeString()}
                            </span>
                          )}
                        </div>
                      ) : (
                        <span className="text-textSecondary">Unavailable</span>
                      )}
                    </td>
                    <td className="py-2.5 pr-3 font-mono">
                      {moveNum !== null ? (
                        <span
                          className={
                            moveNum >= 0 ? "text-[#20C997]" : "text-[#F05D5E]"
                          }
                        >
                          {moveNum >= 0 ? "+" : ""}
                          {moveNum.toFixed(2)}%
                        </span>
                      ) : (
                        <span className="text-textSecondary">—</span>
                      )}
                    </td>
                    <td className="py-2.5 pr-3">
                      <StatusBadge
                        label={item.status}
                        variant={item.is_tradable ? "success" : "danger"}
                      />
                    </td>
                    <td className="py-2.5 text-right">
                      <div className="inline-flex items-center gap-1.5">
                        <button
                          type="button"
                          aria-label={
                            isFav
                              ? `Remove ${item.symbol} from favorites`
                              : `Add ${item.symbol} to favorites`
                          }
                          onClick={() => onToggleFavorite(item.id)}
                          className={`rounded-lg border p-1.5 transition ${
                            isFav
                              ? "border-gold/45 bg-gold/15 text-champagne"
                              : "border-borderSubtle text-textSecondary hover:text-white"
                          }`}
                        >
                          <Star
                            className={`h-3.5 w-3.5 ${isFav ? "fill-current" : ""}`}
                          />
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setSelectedAssetId(item.id);
                            navigate(ROUTES.TRADE);
                          }}
                          className="rounded-lg border border-gold/35 bg-gold/10 px-2.5 py-1 text-[11px] font-semibold text-champagne hover:bg-gold/20"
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
    </Card>
  );
}
