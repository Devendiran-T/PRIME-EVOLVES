import { ArrowDownToLine } from "lucide-react";
import { EmptyState } from "../common/EmptyState";
import type { DepositRecord } from "../../services/depositService";
import { DepositStatusBadge } from "./DepositStatusBadge";

interface DepositHistoryTableProps {
  deposits: DepositRecord[];
  onSelectDeposit: (depositReference: string) => void;
}

export function DepositHistoryTable({
  deposits,
  onSelectDeposit,
}: DepositHistoryTableProps) {
  if (deposits.length === 0) {
    return (
      <EmptyState
        icon={<ArrowDownToLine className="h-5 w-5" />}
        title="No deposit requests yet"
        description="Start a sandbox checkout session on the left to test verified gateway deposits."
      />
    );
  }

  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left text-xs">
        <thead>
          <tr className="border-b border-borderSubtle text-[11px] uppercase tracking-wider text-textSecondary">
            <th className="py-2 pr-3">Reference</th>
            <th className="py-2 pr-3">Method</th>
            <th className="py-2 pr-3 text-right">Amount</th>
            <th className="py-2 pr-3">Status</th>
            <th className="py-2 text-right">Action</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-borderSubtle/60">
          {deposits.map((dep) => (
            <tr key={dep.deposit_reference} className="hover:bg-white/[0.02]">
              <td className="py-2.5 pr-3 font-mono text-[11px] text-white">
                {dep.deposit_reference}
              </td>
              <td className="py-2.5 pr-3 text-textSecondary">
                {dep.payment_method_code.replace("SANDBOX_", "")}
              </td>
              <td className="py-2.5 pr-3 text-right font-mono text-white">
                {Number(dep.requested_amount).toFixed(2)} {dep.requested_currency}
              </td>
              <td className="py-2.5 pr-3">
                <DepositStatusBadge status={dep.status} />
              </td>
              <td className="py-2.5 text-right">
                <button
                  type="button"
                  onClick={() => onSelectDeposit(dep.deposit_reference)}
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
  );
}
