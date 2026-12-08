import { ArrowDown, ArrowUp, Star, Trash2 } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import { Card } from "../../../components/common/Card";
import { EmptyState } from "../../../components/common/EmptyState";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import type { DashboardMarketItem } from "../../../services/dashboardService";
import { useTerminalStore } from "../../terminal/stores/useTerminalStore";

interface DashboardWatchlistPreviewProps {
  items: DashboardMarketItem[];
  onMove: (index: number, direction: -1 | 1) => void;
  onRemove: (assetId: number) => void;
}

export function DashboardWatchlistPreview({
  items,
  onMove,
  onRemove,
}: DashboardWatchlistPreviewProps) {
  const navigate = useNavigate();
  const setSelectedAssetId = useTerminalStore((s) => s.setSelectedAssetId);

  return (
    <Card
      title="Favorite Assets / Watchlist"
      subtitle="Persisted watchlist with quick terminal launch and ordering"
      actions={
        <Link
          to={ROUTES.WATCHLIST}
          className="text-xs font-semibold text-champagne hover:text-gold"
        >
          Full Watchlist →
        </Link>
      }
    >
      {items.length === 0 ? (
        <EmptyState
          icon={<Star className="h-5 w-5" />}
          title="No favorite assets yet"
          description="Star instruments in Market Overview to track and reorder them here."
        />
      ) : (
        <div className="space-y-2.5">
          {items.map((asset, index) => (
            <div
              key={asset.id}
              className="flex items-center justify-between gap-3 rounded-xl border border-borderSubtle bg-obsidianPanel px-3.5 py-2.5 text-xs transition hover:border-gold/35"
            >
              <div className="min-w-0">
                <div className="flex items-center gap-2">
                  <span className="font-mono font-bold text-white">
                    {asset.symbol}
                  </span>
                  <StatusBadge
                    label={asset.market_type}
                    variant={asset.market_type === "LIVE" ? "success" : "warning"}
                  />
                  <StatusBadge
                    label={asset.status}
                    variant={asset.is_tradable ? "success" : "danger"}
                  />
                </div>
                <p className="mt-0.5 truncate text-[11px] text-textSecondary">
                  {asset.display_name} ·{" "}
                  {asset.latest_price
                    ? `Price: ${Number(asset.latest_price).toFixed(5)}`
                    : "Price unavailable"}
                </p>
              </div>

              <div className="flex shrink-0 items-center gap-1">
                <button
                  type="button"
                  aria-label={`Move ${asset.symbol} up`}
                  disabled={index === 0}
                  onClick={() => onMove(index, -1)}
                  className="rounded border border-borderSubtle p-1 text-textSecondary hover:text-white disabled:opacity-30"
                >
                  <ArrowUp className="h-3 w-3" />
                </button>
                <button
                  type="button"
                  aria-label={`Move ${asset.symbol} down`}
                  disabled={index === items.length - 1}
                  onClick={() => onMove(index, 1)}
                  className="rounded border border-borderSubtle p-1 text-textSecondary hover:text-white disabled:opacity-30"
                >
                  <ArrowDown className="h-3 w-3" />
                </button>
                <button
                  type="button"
                  aria-label={`Remove ${asset.symbol} from watchlist`}
                  onClick={() => onRemove(asset.id)}
                  className="rounded border border-borderSubtle p-1 text-[#F05D5E] hover:bg-[#F05D5E]/10"
                >
                  <Trash2 className="h-3 w-3" />
                </button>
                <button
                  type="button"
                  onClick={() => {
                    setSelectedAssetId(asset.id);
                    navigate(ROUTES.TRADE);
                  }}
                  className="ml-1 rounded-lg border border-gold/35 bg-gold/10 px-2.5 py-1 text-[11px] font-semibold text-champagne hover:bg-gold/20"
                >
                  Open
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
