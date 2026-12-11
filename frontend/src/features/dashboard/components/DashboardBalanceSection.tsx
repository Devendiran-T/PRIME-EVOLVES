import { Eye, EyeOff, Lock, ReceiptText, Wallet } from "lucide-react";
import { useState } from "react";
import { Link } from "react-router-dom";
import { AnimatedNumber } from "../../../components/animations/AnimatedNumber";
import { TiltCard3D } from "../../../components/animations/TiltCard3D";
import { Card } from "../../../components/common/Card";
import { ErrorBanner } from "../../../components/common/ErrorBanner";
import { PrimaryButton } from "../../../components/common/PrimaryButton";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { ROUTES } from "../../../constants/routes";
import type { DashboardBalance } from "../../../services/dashboardService";

interface DashboardBalanceSectionProps {
  balance: DashboardBalance | null;
  creatingDemo: boolean;
  accountError: string | null;
  onCreateDemo: () => void;
}

function formatMoney(raw: string | undefined): string {
  const num = Number(raw ?? 0);
  if (!Number.isFinite(num)) return "0.00";
  return num.toLocaleString(undefined, {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  });
}

export function DashboardBalanceSection({
  balance,
  creatingDemo,
  accountError,
  onCreateDemo,
}: DashboardBalanceSectionProps) {
  const [hideBalance, setHideBalance] = useState(false);
  const hasAccount = Boolean(balance?.account_id);
  const currency = balance?.currency ?? "USD";

  return (
    <Card
      title="Account Balance"
      subtitle="Virtual Demo funds are strictly isolated from live capital."
      actions={
        <div className="flex items-center gap-2">
          <StatusBadge label="DEMO VIRTUAL FUNDS" variant="gold" />
          <button
            type="button"
            onClick={() => setHideBalance((v) => !v)}
            aria-label={hideBalance ? "Show balance" : "Hide balance"}
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:border-gold/40 hover:text-white"
          >
            {hideBalance ? (
              <Eye className="h-3.5 w-3.5" />
            ) : (
              <EyeOff className="h-3.5 w-3.5" />
            )}
          </button>
        </div>
      }
    >
      {accountError && (
        <div className="mb-3">
          <ErrorBanner message={accountError} />
        </div>
      )}

      {!hasAccount ? (
        <div className="space-y-3 text-xs text-textSecondary">
          <p>No active Demo trading account initialized yet.</p>
          <PrimaryButton onClick={onCreateDemo} loading={creatingDemo}>
            Create Demo Account ($10,000 Virtual)
          </PrimaryButton>
        </div>
      ) : (
        <div className="space-y-4">
          <TiltCard3D maxTilt={3} className="rounded-xl p-4">
            <div className="flex flex-wrap items-end justify-between gap-4">
              <div>
                <p className="text-[11px] uppercase tracking-wider text-textSecondary">
                  Demo Balance · {balance?.account_number}
                </p>
                <p className="mt-1 font-mono text-3xl font-bold tracking-tight text-white">
                  {hideBalance ? (
                    "••••••"
                  ) : Number.isFinite(Number(balance?.total_balance)) ? (
                    <AnimatedNumber
                      value={Number(balance?.total_balance)}
                      formatter={(v) => formatMoney(String(v))}
                    />
                  ) : (
                    formatMoney(balance?.total_balance)
                  )}{" "}
                  <span className="text-sm font-semibold text-champagne">
                    {currency}
                  </span>
                </p>
              </div>

            <div className="flex items-center rounded-xl border border-borderSubtle bg-obsidian p-1 text-xs">
              <span className="rounded-lg bg-gold/20 px-3 py-1 font-semibold text-champagne">
                Demo Account
              </span>
              <button
                type="button"
                disabled
                title="Live Account mode is disabled pending jurisdiction authorization."
                className="inline-flex cursor-not-allowed items-center gap-1 rounded-lg px-3 py-1 text-textSecondary opacity-60"
              >
                <Lock className="h-3 w-3" />
                <span>Live Account</span>
              </button>
            </div>
            </div>
          </TiltCard3D>

          <div className="grid gap-3 sm:grid-cols-3">
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
              <p className="text-[11px] text-textSecondary">Available Balance</p>
              <p className="mt-1 font-mono text-sm font-bold text-[#20C997]">
                {hideBalance ? "••••" : `${formatMoney(balance?.available_balance)} ${currency}`}
              </p>
            </div>
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
              <p className="text-[11px] text-textSecondary">Reserved Amount</p>
              <p className="mt-1 font-mono text-sm font-bold text-champagne">
                {hideBalance ? "••••" : `${formatMoney(balance?.reserved_balance)} ${currency}`}
              </p>
            </div>
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
              <p className="text-[11px] text-textSecondary">Selected Currency</p>
              <p className="mt-1 font-mono text-sm font-bold text-white">
                {currency} ({balance?.account_type})
              </p>
            </div>
          </div>

          <div className="flex flex-wrap gap-2 border-t border-borderSubtle pt-3">
            <Link
              to={ROUTES.WALLET}
              className="inline-flex items-center gap-1.5 rounded-lg border border-gold/35 bg-gold/10 px-3 py-1.5 text-xs font-semibold text-champagne hover:bg-gold/20"
            >
              <Wallet className="h-3.5 w-3.5" />
              <span>Open Wallet</span>
            </Link>
            <Link
              to={ROUTES.TRANSACTIONS}
              className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-1.5 text-xs font-medium text-white hover:border-gold/35"
            >
              <ReceiptText className="h-3.5 w-3.5 text-gold" />
              <span>Transaction History</span>
            </Link>
          </div>
        </div>
      )}
    </Card>
  );
}
