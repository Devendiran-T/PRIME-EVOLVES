import { Gift } from "lucide-react";
import { EmptyState } from "../common/EmptyState";
import type { PromotionalReward } from "../../services/promotionsService";
import { BonusStatusBadge } from "./BonusStatusBadge";

interface RewardsHistoryTableProps {
  rewards: PromotionalReward[];
  statusFilter: string;
  onFilterChange: (status: string) => void;
  onInspect: (rewardReference: string) => void;
}

const STATUS_FILTERS = ["", "ACTIVE", "LOCKED", "COMPLETED", "EXPIRED", "CANCELLED"];

export function RewardsHistoryTable({
  rewards,
  statusFilter,
  onFilterChange,
  onInspect,
}: RewardsHistoryTableProps) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {STATUS_FILTERS.map((opt) => (
          <button
            key={opt || "ALL"}
            type="button"
            onClick={() => onFilterChange(opt)}
            className={`rounded-lg border px-2.5 py-1 text-[11px] font-medium transition ${
              statusFilter === opt
                ? "border-gold bg-gold/15 text-champagne"
                : "border-borderSubtle bg-obsidianPanel text-textSecondary hover:text-white"
            }`}
          >
            {opt || "All Rewards"}
          </button>
        ))}
      </div>

      {rewards.length === 0 ? (
        <EmptyState
          icon={<Gift className="h-5 w-5" />}
          title="No promotional rewards yet"
          description="Activate an eligible sandbox campaign or apply a promo code to see rewards here."
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-borderSubtle text-[11px] uppercase tracking-wider text-textSecondary">
                <th className="py-2 pr-3">Reference</th>
                <th className="py-2 pr-3">Campaign</th>
                <th className="py-2 pr-3 text-right">Amount</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-borderSubtle/60">
              {rewards.map((r) => (
                <tr key={r.reward_reference} className="hover:bg-white/[0.02]">
                  <td className="py-2.5 pr-3 font-mono text-[11px] text-white">
                    {r.reward_reference}
                  </td>
                  <td className="py-2.5 pr-3 text-textSecondary">
                    {r.campaign_name}
                  </td>
                  <td className="py-2.5 pr-3 text-right font-mono text-emerald-400">
                    ${Number(r.reward_amount).toFixed(2)} {r.currency}
                  </td>
                  <td className="py-2.5 pr-3">
                    <BonusStatusBadge status={r.reward_status} />
                  </td>
                  <td className="py-2.5 text-right">
                    <button
                      type="button"
                      onClick={() => onInspect(r.reward_reference)}
                      className="text-[11px] font-semibold text-gold hover:underline"
                    >
                      Inspect
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
