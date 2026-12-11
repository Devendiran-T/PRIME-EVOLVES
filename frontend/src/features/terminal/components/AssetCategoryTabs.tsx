import { Clock, Star } from "lucide-react";
import type { AssetCategory } from "../../../types/market";
import type { MarketFilterType } from "../types/terminal";

interface AssetCategoryTabsProps {
  categories: AssetCategory[];
  selectedCategoryCode: string;
  onSelectCategory: (code: string) => void;
  marketFilter: MarketFilterType;
  onSelectMarketFilter: (filter: MarketFilterType) => void;
}

export function AssetCategoryTabs({
  categories,
  selectedCategoryCode,
  onSelectCategory,
  marketFilter,
  onSelectMarketFilter,
}: AssetCategoryTabsProps) {
  return (
    <div className="space-y-2.5">
      {/* Independent LIVE / OTC separation */}
      <div
        role="tablist"
        aria-label="Market type filter"
        className="grid grid-cols-3 gap-1 rounded-xl border border-[#292929] bg-[#0B0B0B] p-1 text-[11px]"
      >
        {(["ALL", "LIVE", "OTC"] as const).map((type) => (
          <button
            key={type}
            type="button"
            role="tab"
            aria-selected={marketFilter === type}
            onClick={() => onSelectMarketFilter(type)}
            className={`rounded-lg py-1 font-semibold transition-all duration-200 ${
              marketFilter === type
                ? type === "OTC"
                  ? "bg-amber-500/20 text-champagne ring-1 ring-amber-400/40"
                  : type === "LIVE"
                  ? "bg-[#20C997]/20 text-[#20C997] ring-1 ring-[#20C997]/40"
                  : "bg-gradient-to-r from-gold to-champagne text-[#050505]"
                : "text-[#A3A3A3] hover:text-white"
            }`}
          >
            {type}
          </button>
        ))}
      </div>

      {/* Category chips */}
      <div className="flex flex-wrap gap-1">
        <button
          type="button"
          onClick={() => onSelectCategory("FAVORITES")}
          className={`inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-medium transition-colors ${
            selectedCategoryCode === "FAVORITES"
              ? "bg-gold/20 text-champagne ring-1 ring-gold/45"
              : "bg-canvas text-slate-400 hover:text-white"
          }`}
        >
          <Star className="h-3 w-3" />
          <span>Favorites</span>
        </button>

        <button
          type="button"
          onClick={() => onSelectCategory("RECENT")}
          className={`inline-flex items-center gap-1 rounded px-2 py-1 text-[11px] font-medium transition-colors ${
            selectedCategoryCode === "RECENT"
              ? "bg-gold/20 text-champagne ring-1 ring-gold/45"
              : "bg-canvas text-slate-400 hover:text-white"
          }`}
        >
          <Clock className="h-3 w-3" />
          <span>Recent</span>
        </button>

        <button
          type="button"
          onClick={() => onSelectCategory("ALL")}
          className={`rounded px-2 py-1 text-[11px] font-medium transition-colors ${
            selectedCategoryCode === "ALL"
              ? "bg-gold/20 text-champagne ring-1 ring-gold/45"
              : "bg-canvas text-slate-400 hover:text-white"
          }`}
        >
          All
        </button>

        {categories.map((cat) => (
          <button
            key={cat.id}
            type="button"
            onClick={() => onSelectCategory(cat.code)}
            className={`rounded px-2 py-1 text-[11px] font-medium transition-colors ${
              selectedCategoryCode === cat.code
                ? "bg-gold/20 text-champagne ring-1 ring-gold/45"
                : "bg-canvas text-slate-400 hover:text-white"
            }`}
          >
            {cat.code === "FOREX" ? "Currencies" : cat.name}
          </button>
        ))}
      </div>
    </div>
  );
}
