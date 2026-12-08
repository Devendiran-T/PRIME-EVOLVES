const PRESETS = ["25", "50", "100", "250", "500"];

interface WithdrawalAmountInputProps {
  amount: string;
  currency: string;
  minAmount: number;
  maxAmount: number;
  eligibleBalance: number;
  onChange: (value: string) => void;
}

export function WithdrawalAmountInput({
  amount,
  currency,
  minAmount,
  maxAmount,
  eligibleBalance,
  onChange,
}: WithdrawalAmountInputProps) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        {PRESETS.map((preset) => (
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
            ${preset}
          </button>
        ))}
        {eligibleBalance >= minAmount && (
          <button
            type="button"
            onClick={() =>
              onChange(Math.min(eligibleBalance, maxAmount).toFixed(2))
            }
            className="rounded-lg border border-gold/30 bg-gold/5 px-3 py-1.5 text-xs font-semibold text-gold hover:bg-gold/15"
          >
            Max Eligible
          </button>
        )}
      </div>

      <div>
        <div className="flex items-center justify-between">
          <label
            htmlFor="withdraw-amount"
            className="block text-xs font-medium text-textSecondary"
          >
            Withdrawal Amount ({currency})
          </label>
          <span className="text-[11px] text-textSecondary">
            Min ${minAmount.toLocaleString()} • Max ${maxAmount.toLocaleString()}
          </span>
        </div>
        <input
          id="withdraw-amount"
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
