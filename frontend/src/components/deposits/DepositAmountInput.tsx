const AMOUNT_PRESETS = ["50", "100", "250", "500", "1000"];

interface DepositAmountInputProps {
  amount: string;
  currency: string;
  minAmount: number;
  maxAmount: number;
  onChange: (value: string) => void;
}

export function DepositAmountInput({
  amount,
  currency,
  minAmount,
  maxAmount,
  onChange,
}: DepositAmountInputProps) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-2">
        {AMOUNT_PRESETS.map((preset) => (
          <button
            key={preset}
            type="button"
            onClick={() => onChange(preset)}
            className={`rounded-lg border px-3 py-1.5 font-mono text-xs font-semibold transition ${
              amount === preset
                ? "border-gold bg-gold/15 text-champagne"
                : "border-borderSubtle bg-obsidianPanel text-textSecondary hover:text-white"
            }`}
          >
            {currency === "EUR" ? "€" : currency === "GBP" ? "£" : "$"}
            {preset}
          </button>
        ))}
      </div>

      <div>
        <div className="flex items-center justify-between">
          <label
            htmlFor="deposit-amount"
            className="block text-xs font-medium text-textSecondary"
          >
            Amount ({currency})
          </label>
          <span className="text-[11px] text-textSecondary">
            Min {minAmount.toLocaleString()} • Max {maxAmount.toLocaleString()} {currency}
          </span>
        </div>
        <input
          id="deposit-amount"
          type="number"
          min={minAmount}
          max={maxAmount}
          step="0.01"
          value={amount}
          onChange={(e) => onChange(e.target.value)}
          className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-sm text-white focus:border-gold focus:outline-none"
        />
      </div>
    </div>
  );
}
