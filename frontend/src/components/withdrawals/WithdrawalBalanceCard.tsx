import { BalanceCard } from "../common/BalanceCard";
import type { WithdrawalOverview } from "../../services/withdrawalService";

interface WithdrawalBalanceCardProps {
  overview: WithdrawalOverview | null;
}

export function WithdrawalBalanceCard({ overview }: WithdrawalBalanceCardProps) {
  const eligible = Number(overview?.eligible_balance ?? 0);
  const pending = Number(overview?.pending_withdrawal_amount ?? 0);
  const currency = overview?.currency ?? "USD";

  return (
    <div className="space-y-3">
      <BalanceCard
        label="Eligible Sandbox Withdrawal Balance"
        amount={eligible.toLocaleString(undefined, {
          minimumFractionDigits: 2,
          maximumFractionDigits: 2,
        })}
        currency={currency}
        mode="SANDBOX"
        subtitle={`Pending reserved: $${pending.toFixed(2)} ${currency} • Daily used: $${Number(overview?.daily_used ?? 0).toFixed(2)} / $${Number(overview?.daily_limit ?? 10000).toLocaleString()}`}
      />
    </div>
  );
}
