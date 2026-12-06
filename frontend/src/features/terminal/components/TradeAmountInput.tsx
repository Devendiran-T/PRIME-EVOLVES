import { Minus, Plus } from "lucide-react";

interface TradeAmountInputProps {
  value: string;
  currency: string;
  minAmount: number;
  maxAmount: number;
  onChange: (value: string) => void;
}

const QUICK_PRESETS = [1, 5, 10, 25, 50, 100];

export function TradeAmountInput({
  value,
  currency,
  minAmount,
  maxAmount,
  onChange,
}: TradeAmountInputProps) {
  const numeric = Number(value) || 0;
  const isBelowMin = numeric < minAmount;
  const isAboveMax = numeric > maxAmount;

  const adjust = (delta: number) => {
    const next = Math.max(minAmount, Math.min(maxAmount, numeric + delta));
    onChange(String(next));
  };

  return (
    <div className="space-y-2">
      <div className="flex items-center justify-between text-[11px] text-slate-400">
        <span className="font-medium">Investment ({currency})</span>
        <span className="font-mono text-[10px]">
          Min {minAmount} / Max {maxAmount}
        </span>
      </div>

      <div className="flex items-center rounded-md border border-borderSubtle bg-canvas">
        <button
          type="button"
          onClick={() => adjust(-1)}
          aria-label="Decrease trade amount"
          className="px-2.5 py-2 text-slate-400 hover:bg-elevated hover:text-white"
        >
          <Minus className="h-3.5 w-3.5" />
        </button>

        <input
          type="number"
          inputMode="decimal"
          min={minAmount}
          max={maxAmount}
          step="1"
          value={value}
          onChange={(e) => onChange(e.target.value)}
          aria-label="Trade amount"
          className="w-full bg-transparent text-center font-mono text-sm font-semibold text-white focus:outline-none"
        />

        <button
          type="button"
          onClick={() => adjust(1)}
          aria-label="Increase trade amount"
          className="px-2.5 py-2 text-slate-400 hover:bg-elevated hover:text-white"
        >
          <Plus className="h-3.5 w-3.5" />
        </button>
      </div>

      {(isBelowMin || isAboveMax) && (
        <p role="alert" className="text-[11px] text-rose-400">
          {isBelowMin
            ? `Minimum trade amount is ${minAmount} ${currency}.`
            : `Maximum trade amount is ${maxAmount} ${currency}.`}
        </p>
      )}

      <div className="grid grid-cols-3 gap-1">
        {QUICK_PRESETS.map((preset) => (
          <button
            key={preset}
            type="button"
            onClick={() => onChange(String(preset))}
            className="rounded border border-borderSubtle bg-canvas py-1 font-mono text-[11px] text-slate-300 hover:bg-elevated hover:text-white"
          >
            {preset}
          </button>
        ))}
      </div>
    </div>
  );
}
