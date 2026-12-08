import { Lock } from "lucide-react";
import { useState } from "react";
import { accountService } from "../../services/accountService";
import { extractApiErrorMessage } from "../../services/apiClient";
import { useAuthStore } from "../../stores/useAuthStore";
import { StatusBadge } from "../common/StatusBadge";

export function AccountModeSelector() {
  const { activeAccount, setActiveAccount } = useAuthStore();
  const [error, setError] = useState<string | null>(null);
  const [switching, setSwitching] = useState(false);

  const handleSelectDemo = async () => {
    setError(null);
    setSwitching(true);
    try {
      const updated = await accountService.switchAccountMode("DEMO");
      setActiveAccount(updated);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSwitching(false);
    }
  };

  return (
    <div className="flex items-center gap-2">
      <div className="flex items-center rounded-lg border border-borderSubtle bg-canvas p-0.5 text-xs">
        <button
          type="button"
          onClick={handleSelectDemo}
          disabled={switching}
          className={`inline-flex items-center whitespace-nowrap rounded-md px-2 py-1 text-[11px] font-medium transition-colors sm:px-2.5 sm:text-xs ${
            activeAccount?.account_type !== "REAL"
              ? "bg-amber-500/20 text-amber-300"
              : "text-slate-400 hover:text-slate-200"
          }`}
        >
          DEMO
          {activeAccount ? (
            <span className="ml-1.5 font-mono">
              {Number(activeAccount.balance).toLocaleString(undefined, {
                minimumFractionDigits: 2,
                maximumFractionDigits: 2,
              })}{" "}
              {activeAccount.currency}
            </span>
          ) : null}
        </button>

        <button
          type="button"
          disabled
          title="Real-money accounts are disabled until regulatory authorization."
          className="hidden cursor-not-allowed items-center gap-1 whitespace-nowrap rounded-md px-2.5 py-1 font-medium text-slate-500 md:inline-flex"
        >
          <Lock className="h-3 w-3" />
          <span>REAL (Locked)</span>
        </button>
      </div>

      {error && <StatusBadge label={error} variant="danger" />}
    </div>
  );
}
