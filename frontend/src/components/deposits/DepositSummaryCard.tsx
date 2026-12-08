import type { PaymentMethod } from "../../services/depositService";

const FX_RATES: Record<string, number> = {
  USD: 1,
  USDT: 1,
  EUR: 1.08,
  GBP: 1.26,
};

interface DepositSummaryCardProps {
  method: PaymentMethod | undefined;
  amount: number;
  currency: string;
}

export function DepositSummaryCard({
  method,
  amount,
  currency,
}: DepositSummaryCardProps) {
  const safeAmount = Number.isFinite(amount) && amount > 0 ? amount : 0;
  let fee = 0;
  if (method) {
    const val = Number(method.fee_value);
    fee = method.fee_type === "FLAT" ? val : (safeAmount * val) / 100;
  }
  const net = Math.max(0, safeAmount - fee);
  const fx = FX_RATES[currency] ?? 1;
  const creditedUsd = net * fx;

  return (
    <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-4 text-xs">
      <p className="font-semibold uppercase tracking-wider text-textSecondary">
        Deposit Summary
      </p>
      <div className="mt-3 space-y-2">
        <div className="flex justify-between">
          <span className="text-textSecondary">Payment Channel</span>
          <span className="font-medium text-white">
            {method ? method.display_name : "Select a method"}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="text-textSecondary">Requested Amount</span>
          <span className="font-mono text-white">
            {safeAmount.toFixed(2)} {currency}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="text-textSecondary">Gateway Fee</span>
          <span className="font-mono text-amber-300">
            -{fee.toFixed(2)} {currency}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="text-textSecondary">Exchange Rate</span>
          <span className="font-mono text-textSecondary">
            1 {currency} = {fx.toFixed(4)} USD
          </span>
        </div>
        <div className="border-t border-borderSubtle pt-2 flex justify-between text-sm font-semibold">
          <span className="text-champagne">Estimated Sandbox Credit</span>
          <span className="font-mono text-emerald-400">
            ${creditedUsd.toFixed(2)} USD
          </span>
        </div>
      </div>
    </div>
  );
}
