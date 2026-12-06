import { Clock } from "lucide-react";

interface ExpirySelectorProps {
  supportedOptions: number[];
  value: number;
  onChange: (seconds: number) => void;
}

const DEFAULT_EXPIRY_OPTIONS = [60, 120, 300];

function formatExpiry(seconds: number): string {
  if (seconds < 60) return `${seconds}s`;
  const mins = Math.floor(seconds / 60);
  const rem = seconds % 60;
  return rem === 0 ? `${mins}m` : `${mins}m ${rem}s`;
}

export function ExpirySelector({
  supportedOptions,
  value,
  onChange,
}: ExpirySelectorProps) {
  const options = Array.from(
    new Set(
      supportedOptions.length > 0 ? supportedOptions : DEFAULT_EXPIRY_OPTIONS
    )
  ).sort((a, b) => a - b);

  return (
    <div className="space-y-1.5">
      <div className="flex items-center justify-between text-[11px] text-slate-400">
        <span className="inline-flex items-center gap-1 font-medium">
          <Clock className="h-3 w-3" />
          <span>Expiry Time</span>
        </span>
        <span className="font-mono font-semibold text-white">
          {formatExpiry(value)}
        </span>
      </div>

      <div className="grid grid-cols-3 gap-1.5">
        {options.map((sec) => (
          <button
            key={sec}
            type="button"
            onClick={() => onChange(sec)}
            aria-pressed={value === sec}
            className={`rounded-md border py-1.5 font-mono text-xs font-medium transition-colors ${
              value === sec
                ? "border-accent bg-accent/15 text-accent"
                : "border-borderSubtle bg-canvas text-slate-300 hover:bg-elevated"
            }`}
          >
            {formatExpiry(sec)}
          </button>
        ))}
      </div>
    </div>
  );
}
