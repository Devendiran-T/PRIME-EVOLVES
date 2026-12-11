import { Star } from "lucide-react";
import { memo } from "react";
import type { Asset } from "../../../types/market";

interface AssetListItemProps {
  asset: Asset;
  isSelected: boolean;
  isFavorite: boolean;
  onSelect: (asset: Asset) => void;
  onToggleFavorite: (assetId: number) => void;
}

export const AssetListItem = memo(function AssetListItem({
  asset,
  isSelected,
  isFavorite,
  onSelect,
  onToggleFavorite,
}: AssetListItemProps) {
  return (
    <div
      className={`group flex items-center justify-between rounded-xl border px-2.5 py-2 text-xs transition-all duration-200 ${
        isSelected
          ? "border-gold/60 bg-gold/10 shadow-[inset_2px_0_0_#D6A94F,0_0_16px_rgba(214,169,79,0.12)]"
          : "border-transparent bg-[#151515]/70 hover:-translate-y-[1px] hover:border-gold/30 hover:bg-[#151515]"
      }`}
    >
      <button
        type="button"
        onClick={() => onSelect(asset)}
        className="flex min-w-0 flex-1 items-center justify-between gap-2 text-left"
      >
        <div className="min-w-0">
          <div className="flex items-center gap-1.5">
            <span className="truncate font-mono font-semibold text-white">
              {asset.symbol}
            </span>
            <span
              className={`rounded px-1.5 py-0.5 text-[9px] font-bold ${
                asset.market_type === "OTC"
                  ? "bg-amber-500/20 text-champagne"
                  : "bg-[#20C997]/15 text-[#20C997]"
              }`}
            >
              {asset.market_type}
            </span>
          </div>
          <p className="truncate text-[11px] text-slate-400">
            {asset.display_name}
          </p>
        </div>

        <div className="shrink-0 text-right">
          {asset.is_tradable && asset.payout_percentage ? (
            <span className="font-mono text-xs font-semibold text-champagne">
              {Number(asset.payout_percentage).toFixed(0)}%
            </span>
          ) : (
            <span className="text-[10px] font-medium text-[#F05D5E]">
              {asset.status}
            </span>
          )}
        </div>
      </button>

      <button
        type="button"
        onClick={() => onToggleFavorite(asset.id)}
        aria-label={
          isFavorite
            ? `Remove ${asset.symbol} from favorites`
            : `Add ${asset.symbol} to favorites`
        }
        className="ml-2 shrink-0 rounded p-1 text-slate-500 transition-transform duration-150 hover:bg-surface hover:text-amber-400 active:scale-125"
      >
        <Star
          className={`h-3.5 w-3.5 transition-transform duration-150 ${
            isFavorite ? "scale-110 fill-amber-400 text-amber-400" : ""
          }`}
        />
      </button>
    </div>
  );
});
