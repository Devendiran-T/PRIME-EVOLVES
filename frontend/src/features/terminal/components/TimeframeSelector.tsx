interface TimeframeSelectorProps {
  supportedTimeframes: string[];
  value: string;
  onChange: (tf: string) => void;
}

const ALL_CHART_TIMEFRAMES = [
  "5s",
  "15s",
  "30s",
  "1m",
  "2m",
  "5m",
  "15m",
  "30m",
  "1h",
  "4h",
  "1d",
  "1w",
];

const FALLBACK_ENABLED_TIMEFRAMES = new Set([
  "1m",
  "2m",
  "5m",
  "15m",
  "30m",
  "1h",
  "4h",
  "1d",
  "1w",
]);

export function TimeframeSelector({
  supportedTimeframes,
  value,
  onChange,
}: TimeframeSelectorProps) {
  const supportedSet =
    supportedTimeframes.length > 0
      ? new Set(supportedTimeframes)
      : FALLBACK_ENABLED_TIMEFRAMES;

  return (
    <div
      role="group"
      aria-label="Chart timeframes"
      className="flex max-w-full items-center gap-0.5 overflow-x-auto rounded-md border border-borderSubtle bg-canvas p-0.5"
    >
      {ALL_CHART_TIMEFRAMES.map((tf) => {
        const enabled = supportedSet.has(tf) || value === tf;
        return (
          <button
            key={tf}
            type="button"
            disabled={!enabled}
            title={
              enabled
                ? `Switch chart to ${tf}`
                : `${tf} requires a live tick feed not supported by this source`
            }
            onClick={() => onChange(tf)}
            aria-pressed={value === tf}
            className={`shrink-0 rounded px-2 py-1 font-mono text-[11px] font-medium transition-colors ${
              value === tf
                ? "bg-accent font-bold text-slate-950"
                : enabled
                ? "text-slate-400 hover:text-white"
                : "cursor-not-allowed text-slate-600 opacity-50"
            }`}
          >
            {tf}
          </button>
        );
      })}
    </div>
  );
}
