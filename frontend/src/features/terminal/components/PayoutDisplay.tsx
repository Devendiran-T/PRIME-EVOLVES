import { calculatePotentialPayout, formatMoney } from "../utils/payout";

interface PayoutDisplayProps {
  amount: string;
  payoutPercentage: string | null;
  currency: string;
  payoutAvailable?: boolean;
}

export function PayoutDisplay({
  amount,
  payoutPercentage,
  currency,
  payoutAvailable = payoutPercentage !== null && Number(payoutPercentage) > 0,
}: PayoutDisplayProps) {
  const result = calculatePotentialPayout(
    amount,
    payoutAvailable ? payoutPercentage : null
  );

  return (
    <div className="flex flex-col items-center justify-center gap-0.5 py-1 text-center text-xs">
      <div className="flex flex-wrap items-center justify-center gap-1.5">
        <span className="text-zinc-400">Your payout:</span>
        {result.payoutPercentage ? (
          <>
            <span className="font-mono font-bold tabular-nums text-white transition-all duration-200">
              {result.potentialReturn
                ? `${formatMoney(result.potentialReturn)} ${currency}`
                : "—"}
            </span>
            <span className="rounded bg-[#C9A24B]/15 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[#C9A24B]">
              {result.payoutPercentage}%
            </span>
          </>
        ) : (
          <span className="font-mono text-[11px] text-zinc-500">
            Payout unavailable
          </span>
        )}
      </div>
      {result.payoutPercentage && result.potentialProfit && (
        <span className="font-mono text-[10px] tabular-nums text-emerald-400/90 transition-all duration-200">
          Profit: +{formatMoney(result.potentialProfit)} {currency}
        </span>
      )}
    </div>
  );
}
