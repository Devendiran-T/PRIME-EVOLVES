import type {
  PayoutDestination,
  PayoutMethod,
} from "../../services/withdrawalService";

interface WithdrawalSummaryCardProps {
  method: PayoutMethod | undefined;
  destination: PayoutDestination | undefined;
  amount: number;
  currency: string;
}

export function WithdrawalSummaryCard({
  method,
  destination,
  amount,
  currency,
}: WithdrawalSummaryCardProps) {
  const safeAmount = Number.isFinite(amount) && amount > 0 ? amount : 0;
  let fee = 0;
  if (method) {
    const cfg = method.fee_configuration || {};
    const val = Number(cfg.value ?? 0);
    fee = cfg.type === "PERCENT" ? (safeAmount * val) / 100 : val;
  }
  const finalPayout = Math.max(0, safeAmount - fee);

  return (
    <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-4 text-xs">
      <p className="font-semibold uppercase tracking-wider text-textSecondary">
        Withdrawal Summary
      </p>
      <div className="mt-3 space-y-2">
        <div className="flex justify-between">
          <span className="text-textSecondary">Payout Method</span>
          <span className="font-medium text-white">
            {method ? method.method_name : "Select method"}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="text-textSecondary">Destination</span>
          <span className="font-medium text-white">
            {destination ? destination.masked_destination : "Select verified destination"}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="text-textSecondary">Requested Amount</span>
          <span className="font-mono text-white">
            {safeAmount.toFixed(2)} {currency}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="text-textSecondary">Processing Fee</span>
          <span className="font-mono text-amber-300">
            -{fee.toFixed(2)} {currency}
          </span>
        </div>
        <div className="flex justify-between">
          <span className="text-textSecondary">Estimated Processing</span>
          <span className="text-textSecondary">
            {method?.processing_time ?? "—"}
          </span>
        </div>
        <div className="flex justify-between border-t border-borderSubtle pt-2 text-sm font-semibold">
          <span className="text-champagne">Final Payout Amount</span>
          <span className="font-mono text-emerald-400">
            ${finalPayout.toFixed(2)} {currency}
          </span>
        </div>
      </div>
    </div>
  );
}
