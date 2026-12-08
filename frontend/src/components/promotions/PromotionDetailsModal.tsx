import { X } from "lucide-react";
import { PrimaryButton } from "../common/PrimaryButton";
import type { PromotionCampaign } from "../../services/promotionsService";

interface PromotionDetailsModalProps {
  campaign: PromotionCampaign | null;
  busy: boolean;
  onClose: () => void;
  onActivate: (campaignId: number) => void;
}

export function PromotionDetailsModal({
  campaign,
  busy,
  onClose,
  onActivate,
}: PromotionDetailsModalProps) {
  if (!campaign) return null;

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 p-4 backdrop-blur-xs"
      role="dialog"
      aria-label="Promotion Details"
    >
      <div className="w-full max-w-lg rounded-2xl border border-gold/40 bg-[#0B0F17] p-6 shadow-2xl">
        <div className="flex items-center justify-between border-b border-borderSubtle pb-3">
          <div>
            <p className="text-[11px] font-semibold uppercase tracking-wider text-gold">
              {campaign.promotion_type} • {campaign.environment}
            </p>
            <h3 className="text-sm font-semibold text-white">
              {campaign.campaign_name}
            </h3>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close promotion details"
            className="rounded-lg border border-borderSubtle p-1.5 text-textSecondary hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="mt-4 space-y-3 text-xs">
          <p className="text-textSecondary">{campaign.description}</p>
          <div className="space-y-1.5 rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
            <div className="flex justify-between">
              <span className="text-textSecondary">Reward</span>
              <span className="font-mono font-semibold text-gold">
                {campaign.reward_type === "PERCENT"
                  ? `${Number(campaign.reward_value).toFixed(0)}% (max $${Number(campaign.maximum_reward).toFixed(2)})`
                  : `$${Number(campaign.reward_value).toFixed(2)} ${campaign.currency}`}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Minimum Qualifying</span>
              <span className="font-mono text-white">
                ${Number(campaign.minimum_qualifying_amount).toFixed(2)}{" "}
                {campaign.currency}
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Per-User Limit</span>
              <span className="text-white">
                {campaign.user_claim_count} / {campaign.per_user_limit} claimed
              </span>
            </div>
            <div className="flex justify-between">
              <span className="text-textSecondary">Campaign Window</span>
              <span className="text-white">
                {new Date(campaign.start_at).toLocaleDateString()} –{" "}
                {new Date(campaign.end_at).toLocaleDateString()}
              </span>
            </div>
          </div>

          <div className="rounded-xl border border-borderSubtle bg-obsidianPanel p-3.5">
            <p className="font-semibold text-white">
              Terms &amp; Conditions ({campaign.terms_version})
            </p>
            <p className="mt-1 text-textSecondary">{campaign.terms_text}</p>
          </div>
        </div>

        <div className="mt-5 flex justify-end gap-2">
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg border border-borderSubtle px-3.5 py-2 text-xs text-textSecondary hover:text-white"
          >
            Close
          </button>
          {campaign.activation_requirement !== "PROMO_CODE" &&
            campaign.activation_requirement !== "REFERRAL_QUALIFICATION" && (
              <PrimaryButton
                type="button"
                disabled={busy || !campaign.is_eligible}
                onClick={() => onActivate(campaign.id)}
              >
                {campaign.is_eligible ? "Activate Offer" : "Already Claimed"}
              </PrimaryButton>
            )}
        </div>
      </div>
    </div>
  );
}
