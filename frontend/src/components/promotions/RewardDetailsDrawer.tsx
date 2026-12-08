import { X } from "lucide-react";
import type { PromotionalReward } from "../../services/promotionsService";
import { BonusStatusBadge } from "./BonusStatusBadge";

interface RewardDetailsDrawerProps {
  reward: PromotionalReward | null;
  onClose: () => void;
}

export function RewardDetailsDrawer({
  reward,
  onClose,
}: RewardDetailsDrawerProps) {
  if (!reward) return null;

  const pct = Math.min(100, Math.max(0, Number(reward.completion_percent || 0)));

  return (
    <div
      className="fixed inset-0 z-50 flex justify-end bg-black/60 backdrop-blur-xs"
      role="dialog"
      aria-label="Reward Details"
    >
      <div className="h-full w-full max-w-md overflow-y-auto border-l border-borderSubtle bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-gold">
              Promotional Reward Receipt
            </p>
            <h3 className="mt-0.5 font-mono text-sm font-semibold text-white">
              {reward.reward_reference}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close reward details"
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-4 text-xs">
          <div className="flex items-center justify-between">
            <span className="text-textSecondary">Status</span>
            <BonusStatusBadge status={reward.reward_status} />
          </div>

          <div className="space-y-2 rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
            <div className="flex justify-between">
              <span className="text-textSecondary">Campaign</span>
              <span className="font-medium text-white">{reward.campaign_name}</span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Reward Amount</span>
              <span className="font-mono font-semibold text-emerald-400">
                ${Number(reward.reward_amount).toFixed(2)} {reward.currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Withdrawable Cash</span>
              <span className="font-semibold text-amber-300">
                {reward.is_withdrawable ? "Yes" : "No (Sandbox Non-Withdrawable)"}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Issued</span>
              <span className="text-white">
                {new Date(reward.issued_at).toLocaleString()}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Expires</span>
              <span className="text-white">
                {new Date(reward.expiry_at).toLocaleString()}
              </span>
            </div>
          </div>

          <div className="space-y-2 rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
            <div className="flex justify-between">
              <span className="text-textSecondary">Condition Completion</span>
              <span className="font-mono text-champagne">{pct.toFixed(0)}%</span>
            </div>
            <div className="h-2 w-full overflow-hidden rounded-full bg-obsidian">
              <div
                className="h-full rounded-full bg-gold transition-all"
                style={{ width: `${pct}%` }}
              />
            </div>
          </div>

          {reward.terms_text && (
            <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
              <p className="font-semibold text-white">
                Applicable Terms ({reward.terms_version})
              </p>
              <p className="mt-1 text-textSecondary">{reward.terms_text}</p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
