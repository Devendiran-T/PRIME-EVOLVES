import { ArrowUpRight } from "lucide-react";
import { Link } from "react-router-dom";
import { StatusBadge } from "./StatusBadge";

interface MarketCardProps {
  title: string;
  code: string;
  description?: string | null;
  assetCount?: number;
  marketStatusLabel?: string;
  to: string;
}

export function MarketCard({
  title,
  code,
  description,
  assetCount,
  marketStatusLabel = "LIVE / OTC",
  to,
}: MarketCardProps) {
  return (
    <Link
      to={to}
      className="group flex flex-col justify-between rounded-xl border border-borderSubtle bg-obsidianCard p-4 transition-all duration-200 hover:-translate-y-0.5 hover:border-gold/45"
    >
      <div className="flex items-start justify-between gap-2">
        <div>
          <span className="font-mono text-[10px] font-bold uppercase tracking-widest text-champagne">
            {code}
          </span>
          <h3 className="mt-1 text-sm font-semibold text-white group-hover:text-champagne">
            {title}
          </h3>
        </div>
        <ArrowUpRight className="h-4 w-4 text-textSecondary transition-transform group-hover:translate-x-0.5 group-hover:-translate-y-0.5 group-hover:text-gold" />
      </div>

      {description && (
        <p className="mt-2 line-clamp-2 text-xs text-textSecondary">
          {description}
        </p>
      )}

      <div className="mt-4 flex items-center justify-between border-t border-borderSubtle pt-3 text-[11px]">
        <StatusBadge label={marketStatusLabel} variant="gold" />
        {typeof assetCount === "number" && (
          <span className="font-mono text-textSecondary">
            {assetCount} instruments
          </span>
        )}
      </div>
    </Link>
  );
}
