interface TimeframeSelectorProps {
  supportedTimeframes: string[];
  value: string;
  onChange: (tf: string) => void;
}

const DEFAULT_TIMEFRAMES = ["1m", "2m", "5m"];

export function TimeframeSelector({
  supportedTimeframes,
  value,
  onChange,
}: TimeframeSelectorProps) {
  const options = Array.from(
    new Set([...DEFAULT_TIMEFRAMES, ...supportedTimeframes])
  );

  return (
    <div
      role="group"
      aria-label="Chart timeframes"
      className="flex items-center gap-0.5 rounded-md border border-borderSubtle bg-canvas p-0.5"
    >
      {options.map((tf) => (
        <button
          key={tf}
          type="button"
          onClick={() => onChange(tf)}
          aria-pressed={value === tf}
          className={`rounded px-2 py-1 font-mono text-[11px] font-medium transition-colors ${
            value === tf
              ? "bg-accent text-slate-950 font-bold"
              : "text-slate-400 hover:text-white"
          }`}
        >
          {tf}
        </button>
      ))}
    </div>
  );
}
