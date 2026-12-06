import { useQuery } from "@tanstack/react-query";
import { marketService } from "../../services/marketService";

interface TickerDisplayItem {
  symbol: string;
  price: string;
  change: string;
  icon: "btc" | "eth" | "sol" | "xau" | "aapl";
}

const REFERENCE_TICKER: TickerDisplayItem[] = [
  { symbol: "BTC/USDT", price: "$68,432.17", change: "+2.85%", icon: "btc" },
  { symbol: "ETH/USDT", price: "$3,482.20", change: "+1.72%", icon: "eth" },
  { symbol: "SOL/USDT", price: "$142.36", change: "+3.21%", icon: "sol" },
  { symbol: "XAU/USD", price: "$2,656.48", change: "+0.94%", icon: "xau" },
  { symbol: "AAPL", price: "$248.31", change: "+1.18%", icon: "aapl" },
];

function TickerAssetBadge({ icon }: { icon: TickerDisplayItem["icon"] }) {
  if (icon === "btc") {
    return (
      <span className="flex h-6 w-6 items-center justify-center rounded-full bg-[#F7931A] text-xs font-bold text-white">
        ₿
      </span>
    );
  }
  if (icon === "eth") {
    return (
      <span className="flex h-6 w-6 items-center justify-center rounded-full border border-[#627EEA]/40 bg-[#627EEA]/20 text-xs font-bold text-[#9BB0FF]">
        ♦
      </span>
    );
  }
  if (icon === "sol") {
    return (
      <span className="flex h-6 w-6 items-center justify-center rounded-full border border-[#00FFA3]/30 bg-gradient-to-br from-[#00FFA3]/25 to-[#DC1FFF]/25 text-xs font-bold text-[#00FFA3]">
        ≡
      </span>
    );
  }
  if (icon === "xau") {
    return (
      <span className="flex h-6 w-6 items-center justify-center rounded-full border border-gold/50 bg-gold/25 text-[10px] font-bold text-champagne">
        Au
      </span>
    );
  }
  return (
    <span className="flex h-6 w-6 items-center justify-center rounded-full border border-white/20 bg-white/10 text-white">
      <svg
        viewBox="0 0 24 24"
        fill="currentColor"
        className="h-3.5 w-3.5"
        aria-hidden="true"
      >
        <path d="M16.365 1.43c0 1.14-.493 2.27-1.177 3.08-.744.9-1.99 1.57-2.987 1.57-.12 0-.23-.02-.3-.03-.01-.06-.04-.22-.04-.39 0-1.15.572-2.27 1.206-2.98.804-.94 2.142-1.64 3.248-1.68.03.13.05.28.05.43zm4.565 15.71c-.03.07-.463 1.58-1.518 3.12-.945 1.34-1.94 2.71-3.43 2.71-1.517 0-1.9-.88-3.63-.88-1.698 0-2.302.91-3.67.91-1.377 0-2.332-1.26-3.428-2.8-1.287-1.82-2.323-4.63-2.323-7.28 0-4.28 2.797-6.55 5.552-6.55 1.448 0 2.675.95 3.6.95.865 0 2.222-1.01 3.902-1.01.613 0 2.886.06 4.374 2.19-.13.09-2.383 1.37-2.383 4.19 0 3.26 2.854 4.42 2.955 4.45z" />
      </svg>
    </span>
  );
}

export function MarketTicker() {
  useQuery({
    queryKey: ["landing-ticker-assets"],
    queryFn: () => marketService.listAssets({}),
    retry: false,
    staleTime: 60000,
  });

  return (
    <div
      aria-label="Market ticker"
      className="border-y border-white/10 bg-[#080809]/95 py-3.5"
    >
      <div className="mx-auto flex max-w-[1400px] flex-wrap items-center justify-between gap-4 px-4 sm:px-6 lg:px-10">
        {REFERENCE_TICKER.map((item) => (
          <div
            key={item.symbol}
            className="flex items-center gap-2.5 text-xs sm:text-sm"
          >
            <TickerAssetBadge icon={item.icon} />
            <span className="font-semibold tracking-tight text-zinc-200">
              {item.symbol}
            </span>
            <span className="font-mono font-bold text-white">{item.price}</span>
            <span className="font-mono text-xs font-semibold text-[#22C55E]">
              {item.change}
            </span>
          </div>
        ))}
      </div>
    </div>
  );
}
