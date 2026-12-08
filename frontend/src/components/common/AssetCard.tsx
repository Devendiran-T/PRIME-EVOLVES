import { motion } from "framer-motion";
import { ArrowDown, ArrowUp, Info, Star } from "lucide-react";
import { Fragment } from "react";
import type { Asset } from "../../types/market";
import { StatusBadge } from "./StatusBadge";

interface ReorderControls {
  canMoveUp: boolean;
  canMoveDown: boolean;
  onMoveUp: () => void;
  onMoveDown: () => void;
}

interface AssetCardProps {
  asset: Asset;
  isFavorite?: boolean;
  highlightQuery?: string;
  onToggleFavorite?: (assetId: number) => void;
  onSelectDetails?: (asset: Asset) => void;
  onOpenTrade?: (asset: Asset) => void;
  reorderControls?: ReorderControls;
}

function HighlightedText({ text, query }: { text: string; query?: string }) {
  const trimmed = query?.trim();
  if (!trimmed) {
    return <>{text}</>;
  }
  const escaped = trimmed.replace(/[.*+?^${}()|[\]\\]/g, "\\$&");
  const parts = text.split(new RegExp(`(${escaped})`, "ig"));
  return (
    <>
      {parts.map((part, idx) =>
        part.toLowerCase() === trimmed.toLowerCase() ? (
          <mark
            key={`${part}-${idx}`}
            className="rounded bg-gold/25 px-0.5 text-champagne"
          >
            {part}
          </mark>
        ) : (
          <Fragment key={`${part}-${idx}`}>{part}</Fragment>
        )
      )}
    </>
  );
}

export function AssetCard({
  asset,
  isFavorite = false,
  highlightQuery,
  onToggleFavorite,
  onSelectDetails,
  onOpenTrade,
  reorderControls,
}: AssetCardProps) {
  const pct =
    asset.price_change_pct !== null && asset.price_change_pct !== undefined
      ? Number(asset.price_change_pct)
      : null;

  const hasPrice =
    asset.latest_price !== null && asset.latest_price !== undefined;

  return (
    <motion.div
      layout
      whileHover={{ y: -2 }}
      transition={{ duration: 0.16 }}
      className="flex flex-col justify-between gap-3 rounded-xl border border-borderSubtle bg-obsidianCard p-4 transition-colors duration-200 hover:border-gold/45"
    >
      <div className="flex items-start justify-between gap-3">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="font-mono text-sm font-bold text-white">
              <HighlightedText text={asset.symbol} query={highlightQuery} />
            </span>
            <StatusBadge
              label={asset.market_type}
              variant={asset.market_type === "LIVE" ? "success" : "warning"}
            />
            {asset.exchange && (
              <span className="rounded border border-borderSubtle bg-obsidian px-1.5 py-0.5 font-mono text-[10px] text-textSecondary">
                {asset.exchange}
              </span>
            )}
          </div>

          <p className="mt-1 truncate text-xs text-textSecondary">
            <HighlightedText text={asset.display_name} query={highlightQuery} />
            {" · "}
            {asset.category_code ?? "MARKET"}
            {asset.price_unit ? ` · ${asset.price_unit}` : ""}
          </p>
        </div>

        <div className="text-right">
          {hasPrice ? (
            <p className="font-mono text-sm font-semibold text-white">
              {Number(asset.latest_price).toFixed(asset.price_precision)}
            </p>
          ) : (
            <p className="text-[11px] font-medium text-textSecondary">
              {asset.market_type === "OTC" ? "OTC feed offline" : "Awaiting quote"}
            </p>
          )}
          {pct !== null ? (
            <p
              className={`font-mono text-[11px] font-semibold ${
                pct >= 0 ? "text-emerald" : "text-crimson"
              }`}
            >
              {pct >= 0 ? `+${pct.toFixed(2)}%` : `${pct.toFixed(2)}%`}
            </p>
          ) : (
            <p className="text-[10px] text-textSecondary">—</p>
          )}
        </div>
      </div>

      <div className="flex flex-wrap items-center justify-between gap-2 border-t border-borderSubtle/60 pt-3">
        <div className="flex flex-wrap items-center gap-2 text-[11px]">
          <StatusBadge
            label={asset.status}
            variant={asset.is_tradable ? "success" : "danger"}
          />
          {asset.payout_percentage ? (
            <span className="font-mono font-semibold text-champagne">
              {Number(asset.payout_percentage).toFixed(0)}% Payout
            </span>
          ) : (
            <span className="text-textSecondary">
              {asset.market_type === "OTC" ? "Provider unavailable" : "Unavailable"}
            </span>
          )}
        </div>

        <div className="flex shrink-0 items-center gap-1.5">
          {reorderControls && (
            <>
              <button
                type="button"
                aria-label={`Move ${asset.symbol} up`}
                disabled={!reorderControls.canMoveUp}
                onClick={reorderControls.onMoveUp}
                className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary transition hover:border-gold/35 hover:text-white disabled:cursor-not-allowed disabled:opacity-35"
              >
                <ArrowUp className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                aria-label={`Move ${asset.symbol} down`}
                disabled={!reorderControls.canMoveDown}
                onClick={reorderControls.onMoveDown}
                className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary transition hover:border-gold/35 hover:text-white disabled:cursor-not-allowed disabled:opacity-35"
              >
                <ArrowDown className="h-3.5 w-3.5" />
              </button>
            </>
          )}

          {onSelectDetails && (
            <button
              type="button"
              aria-label={`View details for ${asset.symbol}`}
              onClick={() => onSelectDetails(asset)}
              className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary transition hover:border-gold/35 hover:text-white"
            >
              <Info className="h-3.5 w-3.5" />
            </button>
          )}

          {onToggleFavorite && (
            <motion.button
              type="button"
              whileTap={{ scale: 0.85 }}
              aria-label={
                isFavorite
                  ? `Remove ${asset.symbol} from watchlist`
                  : `Add ${asset.symbol} to watchlist`
              }
              onClick={() => onToggleFavorite(asset.id)}
              className={`rounded-lg border p-1.5 transition ${
                isFavorite
                  ? "border-gold/45 bg-gold/15 text-champagne"
                  : "border-borderSubtle text-textSecondary hover:border-gold/35 hover:text-white"
              }`}
            >
              <Star className={`h-3.5 w-3.5 ${isFavorite ? "fill-current" : ""}`} />
            </motion.button>
          )}

          {onOpenTrade && (
            <button
              type="button"
              onClick={() => onOpenTrade(asset)}
              className="rounded-lg border border-gold/35 bg-gold/10 px-3 py-1.5 text-xs font-semibold text-champagne transition hover:bg-gold/20"
            >
              Trade
            </button>
          )}
        </div>
      </div>
    </motion.div>
  );
}
