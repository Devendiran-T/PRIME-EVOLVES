import { CheckCircle2, X, XCircle } from "lucide-react";
import type { WithdrawalRecord } from "../../services/withdrawalService";
import { WithdrawalStatusBadge } from "./WithdrawalStatusBadge";

interface WithdrawalDetailsDrawerProps {
  withdrawal: WithdrawalRecord | null;
  busy: boolean;
  onClose: () => void;
  onSimulateOutcome: (
    withdrawalReference: string,
    outcome: "COMPLETED" | "FAILED" | "REJECTED"
  ) => void;
  onCancel: (withdrawalReference: string) => void;
}

export function WithdrawalDetailsDrawer({
  withdrawal,
  busy,
  onClose,
  onSimulateOutcome,
  onCancel,
}: WithdrawalDetailsDrawerProps) {
  if (!withdrawal) return null;

  const canSimulate = withdrawal.status === "PROCESSING";
  const canCancel = [
    "REQUESTED",
    "PENDING_VERIFICATION",
    "UNDER_REVIEW",
    "APPROVED",
    "ON_HOLD",
  ].includes(withdrawal.status);

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs"
      role="dialog"
      aria-label="Withdrawal Details"
    >
      <div className="h-full w-full max-w-md overflow-y-auto border-l border-borderSubtle bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gold">
              Withdrawal Receipt
            </p>
            <h3 className="mt-0.5 font-mono text-sm font-semibold text-white">
              {withdrawal.withdrawal_reference}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close withdrawal details"
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-textSecondary">Current Status</span>
            <WithdrawalStatusBadge status={withdrawal.status} />
          </div>

          <div className="space-y-2 rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
            <div className="flex justify-between">
              <span className="text-textSecondary">Environment</span>
              <span className="font-semibold text-amber-300">
                {withdrawal.environment}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Method</span>
              <span className="text-white">{withdrawal.method_name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Destination</span>
              <span className="font-mono text-white">
                {withdrawal.masked_destination}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Requested</span>
              <span className="font-mono text-white">
                {Number(withdrawal.requested_amount).toFixed(2)} {withdrawal.currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Fee</span>
              <span className="font-mono text-amber-300">
                -{Number(withdrawal.fee_amount).toFixed(2)} {withdrawal.currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Final Payout</span>
              <span className="font-mono font-semibold text-emerald-400">
                ${Number(withdrawal.final_payout_amount).toFixed(2)}{" "}
                {withdrawal.currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Reservation State</span>
              <span className="font-mono text-champagne">
                {withdrawal.reservation_state}
              </span>
            </div>
            {withdrawal.provider_payout_reference && (
              <div className="flex justify-between">
                <span className="text-textSecondary">Provider Payout Ref</span>
                <span className="font-mono text-white">
                  {withdrawal.provider_payout_reference}
                </span>
              </div>
            )}
            {(withdrawal.failure_reason || withdrawal.review_reason) && (
              <div className="rounded-lg border border-rose-500/30 bg-rose-500/10 p-2 text-rose-200">
                {withdrawal.failure_reason || withdrawal.review_reason}
              </div>
            )}
          </div>

          {canSimulate && (
            <div className="space-y-2 rounded-xl border border-gold/30 bg-obsidianPanel p-3.5">
              <p className="font-semibold text-white">
                Sandbox Payout Provider Simulation
              </p>
              <p className="text-[11px] text-textSecondary">
                Trigger an authenticated HMAC-signed payout callback from{" "}
                {withdrawal.provider_code}.
              </p>
              <div className="flex flex-wrap gap-2 pt-1">
                <button
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    onSimulateOutcome(withdrawal.withdrawal_reference, "COMPLETED")
                  }
                  className="inline-flex items-center gap-1 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
                >
                  <CheckCircle2 className="h-3.5 w-3.5" />
                  Simulate Payout Completed
                </button>
                <button
                  type="button"
                  disabled={busy}
                  onClick={() =>
                    onSimulateOutcome(withdrawal.withdrawal_reference, "FAILED")
                  }
                  className="inline-flex items-center gap-1 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 disabled:opacity-50"
                >
                  <XCircle className="h-3.5 w-3.5" />
                  Simulate Failure & Release
                </button>
              </div>
            </div>
          )}

          {canCancel && (
            <button
              type="button"
              disabled={busy}
              onClick={() => onCancel(withdrawal.withdrawal_reference)}
              className="w-full rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-2 text-xs font-semibold text-rose-200 hover:bg-rose-500/20 disabled:opacity-50"
            >
              Cancel Request & Release Reservation
            </button>
          )}

          {withdrawal.status_history && withdrawal.status_history.length > 0 && (
            <div>
              <p className="mb-2 font-semibold text-white">Status Timeline</p>
              <div className="space-y-2">
                {withdrawal.status_history.map((item, idx) => (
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
                      <span className="text-[10px] text-textSecondary">
                        {item.changed_by}
                      </span>
                    </div>
                    {item.reason && (
                      <p className="mt-1 text-[11px] text-textSecondary">
                        {item.reason}
                      </p>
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
