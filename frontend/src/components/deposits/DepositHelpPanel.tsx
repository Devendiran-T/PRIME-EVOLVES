import { ShieldAlert } from "lucide-react";

export function DepositHelpPanel() {
  return (
    <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-4 text-xs text-textSecondary space-y-1.5">
      <div className="flex items-center gap-2 font-semibold text-amber-300">
        <ShieldAlert className="h-4 w-4" />
        <span>Sandbox Funding Mode & Wallet Separation</span>
      </div>
      <p>
        Real-money production deposits remain disabled. Sandbox deposits verify the full
        payment session, HMAC-SHA256 webhook verification, and double-entry credit flow
        against an isolated Sandbox Funding Wallet — your Demo Trading Wallet stays
        strictly separate.
      </p>
    </div>
  );
}
