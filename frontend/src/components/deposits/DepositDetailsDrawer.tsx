import { X } from "lucide-react";
import type { DepositRecord } from "../../services/depositService";
import { DepositStatusBadge } from "./DepositStatusBadge";

interface DepositDetailsDrawerProps {
  deposit: DepositRecord | null;
  onClose: () => void;
}

export function DepositDetailsDrawer({
  deposit,
  onClose,
}: DepositDetailsDrawerProps) {
  if (!deposit) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs"
      role="dialog"
      aria-label="Deposit Details"
    >
      <div className="h-full w-full max-w-md overflow-y-auto border-l border-borderSubtle bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gold">
              Deposit Receipt
            </p>
            <h3 className="mt-0.5 font-mono text-sm font-semibold text-white">
              {deposit.deposit_reference}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close deposit details"
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-textSecondary">Current Status</span>
            <DepositStatusBadge status={deposit.status} />
          </div>

          <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5 space-y-2">
            <div className="flex justify-between">
              <span className="text-textSecondary">Environment</span>
              <span className="font-semibold text-amber-300">{deposit.environment}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Method</span>
              <span className="text-white">{deposit.payment_method_name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Requested</span>
              <span className="font-mono text-white">
                {Number(deposit.requested_amount).toFixed(2)} {deposit.requested_currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Fee</span>
              <span className="font-mono text-amber-300">
                {Number(deposit.fee_amount).toFixed(2)} {deposit.requested_currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Credited Amount</span>
              <span className="font-mono font-semibold text-emerald-400">
                ${Number(deposit.credited_amount).toFixed(2)} {deposit.settlement_currency}
              </span>
            </div>
            {deposit.provider_transaction_id && (
              <div className="flex justify-between">
                <span className="text-textSecondary">Provider Tx</span>
                <span className="font-mono text-white">
                  {deposit.provider_transaction_id}
                </span>
              </div>
            )}
          </div>

          {deposit.status_history && deposit.status_history.length > 0 && (
            <div>
              <p className="mb-2 font-semibold text-white">Status Audit Timeline</p>
              <div className="space-y-2">
                {deposit.status_history.map((item, idx) => (
                  <div
                    key={`${item.new_status}-${idx}`}
                    className="rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-semibold text-white">
                        {item.previous_status
                          ? `${item.previous_status} → ${item.new_status}`
                          : item.new_status}
                      </span>
                      <span className="text-[10px] text-textSecondary">{item.source}</span>
                    </div>
                    {item.notes && (
                      <p className="mt-1 text-[11px] text-textSecondary">{item.notes}</p>
                    )}
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
