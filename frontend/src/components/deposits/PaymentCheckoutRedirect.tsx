import { CheckCircle2, Clock, ShieldCheck, XCircle } from "lucide-react";
import type { DepositRecord } from "../../services/depositService";
import { DepositStatusBadge } from "./DepositStatusBadge";

interface PaymentCheckoutRedirectProps {
  deposit: DepositRecord;
  busy: boolean;
  onSimulateOutcome: (
    outcome: "SUCCEEDED" | "FAILED" | "EXPIRED" | "CANCELLED"
  ) => void;
  onCancel: () => void;
}

export function PaymentCheckoutRedirect({
  deposit,
  busy,
  onSimulateOutcome,
  onCancel,
}: PaymentCheckoutRedirectProps) {
  const isPending = deposit.status === "PENDING_PAYMENT" || deposit.status === "CREATED";

  return (
    <div className="rounded-xl border border-gold/40 bg-obsidianPanel p-4 space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-gold" />
            <span className="text-xs font-semibold text-white">
              Sandbox Gateway Checkout Session
            </span>
          </div>
          <p className="mt-0.5 font-mono text-[11px] text-textSecondary">
            Ref: {deposit.deposit_reference} • Session: {deposit.provider_session_id}
          </p>
        </div>
        <DepositStatusBadge status={deposit.status} />
      </div>

      <p className="text-xs text-textSecondary">
        {isPending
          ? "Complete the sandbox payment simulation below. Funds are credited only after signed backend webhook verification."
          : deposit.status === "CREDITED"
            ? `Verified & credited $${Number(deposit.credited_amount).toFixed(2)} USD to your isolated Sandbox Funding Wallet.`
            : deposit.failure_reason || `Session ended with status ${deposit.status}.`}
      </p>

      {isPending && (
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            disabled={busy}
            onClick={() => onSimulateOutcome("SUCCEEDED")}
            className="inline-flex items-center gap-1.5 rounded-lg bg-emerald-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-emerald-500 disabled:opacity-50"
          >
            <CheckCircle2 className="h-3.5 w-3.5" />
            Simulate Payment Success
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => onSimulateOutcome("FAILED")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-rose-500/40 bg-rose-500/10 px-3 py-1.5 text-xs font-semibold text-rose-300 hover:bg-rose-500/20 disabled:opacity-50"
          >
            <XCircle className="h-3.5 w-3.5" />
            Simulate Failure
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={() => onSimulateOutcome("EXPIRED")}
            className="inline-flex items-center gap-1.5 rounded-lg border border-amber-500/40 bg-amber-500/10 px-3 py-1.5 text-xs font-semibold text-amber-300 hover:bg-amber-500/20 disabled:opacity-50"
          >
            <Clock className="h-3.5 w-3.5" />
            Simulate Expiry
          </button>
          <button
            type="button"
            disabled={busy}
            onClick={onCancel}
            className="rounded-lg border border-borderSubtle px-3 py-1.5 text-xs font-medium text-textSecondary hover:text-white disabled:opacity-50"
          >
            Cancel Request
          </button>
        </div>
      )}
    </div>
  );
}
