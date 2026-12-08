import { useState } from "react";
import { Check, Copy, Users } from "lucide-react";
import { EmptyState } from "../common/EmptyState";
import { StatusBadge } from "../common/StatusBadge";
import type { ReferralOverview } from "../../services/promotionsService";

interface ReferralDashboardProps {
  overview: ReferralOverview | null;
}

export function ReferralDashboard({ overview }: ReferralDashboardProps) {
  const [copied, setCopied] = useState(false);

  const handleCopy = async () => {
    if (!overview?.referral_link) return;
    try {
      await navigator.clipboard.writeText(overview.referral_link);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setCopied(false);
    }
  };

  if (!overview) {
    return (
      <EmptyState
        icon={<Users className="h-5 w-5" />}
        title="Referral program loading"
        description="Your personal referral code and invitation statistics are being loaded."
      />
    );
  }

  return (
    <div className="space-y-4">
      <div className="rounded-xl border border-gold/30 bg-obsidianPanel p-4 space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <p className="text-[11px] text-textSecondary">Personal Referral Code</p>
            <p className="font-mono text-base font-bold text-champagne">
              {overview.referral_code}
            </p>
          </div>
          <button
            type="button"
            onClick={() => void handleCopy()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-gold/40 bg-gold/10 px-3 py-1.5 text-xs font-semibold text-champagne hover:bg-gold/20"
          >
            {copied ? (
              <>
                <Check className="h-3.5 w-3.5 text-emerald-400" />
                Copied Link
              </>
            ) : (
              <>
                <Copy className="h-3.5 w-3.5" />
                Copy Referral Link
              </>
            )}
          </button>
        </div>
        <p className="truncate rounded-lg border border-borderSubtle bg-obsidian px-3 py-1.5 font-mono text-[11px] text-textSecondary">
          {overview.referral_link}
        </p>
      </div>

      <div className="grid grid-cols-2 gap-3 sm:grid-cols-4 text-xs">
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
          <p className="text-[10px] text-textSecondary">Registered</p>
          <p className="mt-1 font-mono text-sm font-bold text-white">
            {overview.registered_referrals}
          </p>
        </div>
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
          <p className="text-[10px] text-textSecondary">Qualified</p>
          <p className="mt-1 font-mono text-sm font-bold text-emerald-400">
            {overview.eligible_referrals}
          </p>
        </div>
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
          <p className="text-[10px] text-textSecondary">Pending</p>
          <p className="mt-1 font-mono text-sm font-bold text-amber-300">
            {overview.pending_referrals}
          </p>
        </div>
        <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3">
          <p className="text-[10px] text-textSecondary">Earned (Sandbox)</p>
          <p className="mt-1 font-mono text-sm font-bold text-gold">
            ${Number(overview.total_referral_rewards).toFixed(2)}
          </p>
        </div>
      </div>

      {overview.history.length > 0 && (
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-borderSubtle text-[11px] uppercase text-textSecondary">
                <th className="py-2 pr-3">Referred User</th>
                <th className="py-2 pr-3">Qualification</th>
                <th className="py-2 text-right">Reward</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-borderSubtle/60">
              {overview.history.map((item) => (
                <tr key={item.id}>
                  <td className="py-2 pr-3 font-mono text-white">
                    User #{item.referred_user_id}
                  </td>
                  <td className="py-2 pr-3">
                    <StatusBadge
                      label={item.qualifying_status}
                      variant={
                        item.qualifying_status === "QUALIFIED"
                          ? "success"
                          : "warning"
                      }
                    />
                  </td>
                  <td className="py-2 text-right font-mono text-emerald-400">
                    {item.reward_amount
                      ? `$${Number(item.reward_amount).toFixed(2)}`
                      : "Pending"}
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
