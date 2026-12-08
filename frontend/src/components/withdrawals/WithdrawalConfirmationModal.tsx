import { ShieldCheck, X } from "lucide-react";
import { PrimaryButton } from "../common/PrimaryButton";

interface WithdrawalConfirmationModalProps {
  open: boolean;
  amount: number;
  fee: number;
  finalPayout: number;
  currency: string;
  methodName: string;
  maskedDestination: string;
  processingTime: string;
  busy: boolean;
  onCancel: () => void;
  onConfirm: () => void;
}

export function WithdrawalConfirmationModal({
  open,
  amount,
  fee,
  finalPayout,
  currency,
  methodName,
  maskedDestination,
  processingTime,
  busy,
  onCancel,
  onConfirm,
}: WithdrawalConfirmationModalProps) {
  if (!open) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
      role="dialog"
      aria-label="Confirm Withdrawal Request"
    >
      <div className="w-full max-w-md rounded-2xl border border-gold/40 bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-3">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-gold" />
            <h3 className="text-sm font-semibold text-white">
              Confirm Sandbox Withdrawal
            </h3>
          </div>
          <button
            type="button"
            onClick={onCancel}
            aria-label="Close confirmation modal"
            className="rounded-lg border border-borderSubtle p-1 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-2.5 rounded-xl border border-borderSubtle bg-obsidianPanel p-4 text-xs">
          <div className="flex justify-between">
            <span className="text-textSecondary">Method</span>
            <span className="font-medium text-white">{methodName}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-textSecondary">Destination</span>
            <span className="font-mono text-white">{maskedDestination}</span>
          </div>
          <div className="flex justify-between">
            <span className="text-textSecondary">Requested Amount</span>
            <span className="font-mono text-white">
              {amount.toFixed(2)} {currency}
            </span>
          </div>
          <div className="flex justify-between">
            <span className="text-textSecondary">Fee</span>
            <span className="font-mono text-amber-300">
              -{fee.toFixed(2)} {currency}
            </span>
          </div>
          <div className="flex justify-between border-t border-borderSubtle pt-2 font-semibold">
            <span className="text-champagne">Final Payout</span>
            <span className="font-mono text-emerald-400">
              ${finalPayout.toFixed(2)} {currency}
            </span>
          </div>
          <p className="pt-1 text-[11px] text-textSecondary">
            Estimated processing: {processingTime}. Funds will be atomically reserved from
            your Sandbox Funding Wallet.
          </p>
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={onCancel}
            className="rounded-lg border border-borderSubtle px-3.5 py-2 text-xs text-textSecondary hover:text-white"
          >
            Go Back
          </button>
          <PrimaryButton type="button" disabled={busy} onClick={onConfirm}>
            {busy ? "Reserving & Submitting..." : "Confirm & Submit Request"}
          </PrimaryButton>
        </div>
      </div>
    </div>
  );
}
