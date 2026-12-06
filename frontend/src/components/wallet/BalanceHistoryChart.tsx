import type { AnalyticsRange, WalletAnalytics } from "../../types/wallet";

interface BalanceHistoryChartProps {
  analytics?: WalletAnalytics;
  range: AnalyticsRange;
  isLoading: boolean;
  onRangeChange: (range: AnalyticsRange) => void;
}

const RANGES: { value: AnalyticsRange; label: string }[] = [
  { value: "7d", label: "7 Days" },
  { value: "30d", label: "30 Days" },
  { value: "90d", label: "90 Days" },
  { value: "all", label: "All Time" },
];

export function BalanceHistoryChart({
  analytics,
  range,
  isLoading,
  onRangeChange,
}: BalanceHistoryChartProps) {
  const history = analytics?.history ?? [];

  const renderSvg = () => {
    if (history.length === 0) {
      return (
        <div className="flex h-48 items-center justify-center rounded-xl border border-white/5 bg-[#0c0c0c] text-xs text-zinc-500">
          No historical balance entries in this window yet.
        </div>
      );
    }

    const values = history.map((pt) => Number(pt.balance));
    const min = Math.min(...values);
    const max = Math.max(...values);
    const span = max - min || 1;
    const width = 620;
    const height = 180;
    const padX = 16;
    const padY = 18;

    const coords = history.map((pt, idx) => {
      const x =
        history.length === 1
          ? width / 2
          : padX + (idx / (history.length - 1)) * (width - padX * 2);
      const y =
        padY +
        (1 - (Number(pt.balance) - min) / span) * (height - padY * 2);
      return { x, y, pt };
    });

    const linePath = coords
      .map((c, idx) => `${idx === 0 ? "M" : "L"} ${c.x.toFixed(1)} ${c.y.toFixed(1)}`)
      .join(" ");
    const areaPath = `${linePath} L ${coords[coords.length - 1].x.toFixed(1)} ${height} L ${coords[0].x.toFixed(1)} ${height} Z`;

    return (
      <svg
        viewBox={`0 0 ${width} ${height}`}
        className="h-48 w-full rounded-xl border border-white/5 bg-[#0c0c0c]"
        role="img"
        aria-label="Virtual demo balance history chart"
      >
        <defs>
          <linearGradient id="walletHistoryFill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor="#D6A94F" stopOpacity="0.35" />
            <stop offset="100%" stopColor="#D6A94F" stopOpacity="0.02" />
          </linearGradient>
        </defs>
        {[40, 90, 140].map((y) => (
          <line
            key={y}
            x1="0"
            y1={y}
            x2={width}
            y2={y}
            stroke="rgba(255,255,255,0.05)"
            strokeDasharray="4 4"
          />
        ))}
        {history.length > 1 && (
          <path d={areaPath} fill="url(#walletHistoryFill)" />
        )}
        <path
          d={linePath}
          fill="none"
          stroke="#F5D68B"
          strokeWidth="2.4"
          strokeLinecap="round"
        />
        {coords.map((c) => (
          <circle
            key={c.pt.transaction_reference}
            cx={c.x}
            cy={c.y}
            r="3.2"
            fill="#D6A94F"
            stroke="#050505"
            strokeWidth="1.2"
          />
        ))}
      </svg>
    );
  };

  return (
    <div className="rounded-2xl border border-gold/20 bg-[#151515] p-5">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div>
          <h3 className="text-sm font-bold text-white">Demo Balance History</h3>
          <p className="text-xs text-zinc-400">
            Calculated directly from immutable backend ledger entries
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5">
          {RANGES.map((opt) => (
            <button
              key={opt.value}
              type="button"
              onClick={() => onRangeChange(opt.value)}
              className={`rounded-full px-3 py-1 text-xs font-semibold transition ${
                range === opt.value
                  ? "bg-gradient-to-r from-gold to-champagne text-black"
                  : "border border-white/10 bg-white/[0.03] text-zinc-300 hover:border-gold/40"
              }`}
            >
              {opt.label}
            </button>
          ))}
        </div>
      </div>

      {isLoading ? (
        <div className="h-48 animate-pulse rounded-xl bg-white/5" />
      ) : (
        renderSvg()
      )}
    </div>
  );
}
