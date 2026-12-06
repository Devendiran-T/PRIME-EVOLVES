import { calculatePotentialPayout } from "../utils/payout";

interface PayoutDisplayProps {
  amount: string;
  payoutPercentage: string | null;
  currency: string;
}

export function PayoutDisplay({
  amount,
  payoutPercentage,
  currency,
}: PayoutDisplayProps) {
  const result = calculatePotentialPayout(amount, payoutPercentage);

  return (
    <div className="space-y-1.5 rounded-lg border border-borderSubtle bg-canvas p-3 text-xs">
      <div className="flex items-center justify-between">
        <span className="text-slate-400">Configured Payout</span>
        <span className="font-mono font-semibold text-accent">
          {result.payoutPercentage ? `${result.payoutPercentage}%` : "Not configured"}
        </span>
      </div>

      <div className="flex items-center justify-between">
        <span className="text-slate-400">Potential Profit</span>
        <span className="font-mono font-semibold text-emerald-400">
          {result.potentialProfit ? `+${result.potentialProfit} ${currency}` : "—"}
        </span>
      </div>

      <div className="flex items-center justify-between border-t border-borderSubtle pt-1.5">
        <span className="text-slate-400">Potential Return</span>
        <span className="font-mono font-bold text-white">
          {result.potentialReturn ? `${result.potentialReturn} ${currency}` : "—"}
        </span>
      </div>
    </div>
  );
}
