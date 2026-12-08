import { ArrowUpFromLine } from "lucide-react";
import { EmptyState } from "../common/EmptyState";
import type { WithdrawalRecord } from "../../services/withdrawalService";
import { WithdrawalStatusBadge } from "./WithdrawalStatusBadge";

interface WithdrawalHistoryTableProps {
  withdrawals: WithdrawalRecord[];
  statusFilter: string;
  onFilterChange: (status: string) => void;
  onInspect: (withdrawalReference: string) => void;
}

const FILTER_OPTIONS = [
  "",
  "REQUESTED",
  "UNDER_REVIEW",
  "PROCESSING",
  "COMPLETED",
  "FAILED",
  "REJECTED",
  "CANCELLED",
];

export function WithdrawalHistoryTable({
  withdrawals,
  statusFilter,
  onFilterChange,
  onInspect,
}: WithdrawalHistoryTableProps) {
  return (
    <div className="space-y-3">
      <div className="flex flex-wrap gap-1.5">
        {FILTER_OPTIONS.map((opt) => (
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
            {opt ? opt.replace(/_/g, " ") : "All"}
          </button>
        ))}
      </div>

      {withdrawals.length === 0 ? (
        <EmptyState
          icon={<ArrowUpFromLine className="h-5 w-5" />}
          title="No withdrawal requests"
          description="Submitted sandbox withdrawal requests and payout receipts will appear here."
        />
      ) : (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-borderSubtle text-[11px] uppercase tracking-wider text-textSecondary">
                <th className="py-2 pr-3">Reference</th>
                <th className="py-2 pr-3">Destination</th>
                <th className="py-2 pr-3 text-right">Amount</th>
                <th className="py-2 pr-3">Status</th>
                <th className="py-2 text-right">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-borderSubtle/60">
              {withdrawals.map((w) => (
                <tr key={w.withdrawal_reference} className="hover:bg-white/[0.02]">
                  <td className="py-2.5 pr-3 font-mono text-[11px] text-white">
                    {w.withdrawal_reference}
                  </td>
                  <td className="py-2.5 pr-3 text-textSecondary">
                    {w.masked_destination}
                  </td>
                  <td className="py-2.5 pr-3 text-right font-mono text-white">
                    {Number(w.final_payout_amount).toFixed(2)} {w.currency}
                  </td>
                  <td className="py-2.5 pr-3">
                    <WithdrawalStatusBadge status={w.status} />
                  </td>
                  <td className="py-2.5 text-right">
                    <button
                      type="button"
                      onClick={() => onInspect(w.withdrawal_reference)}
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
