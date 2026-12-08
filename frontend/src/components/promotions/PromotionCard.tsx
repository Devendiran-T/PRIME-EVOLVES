import { PrimaryButton } from "../common/PrimaryButton";
import { StatusBadge } from "../common/StatusBadge";
import type { PromotionCampaign } from "../../services/promotionsService";

interface PromotionCardProps {
  campaign: PromotionCampaign;
  busy: boolean;
  onActivate: (campaignId: number) => void;
  onInspect: (campaign: PromotionCampaign) => void;
}

export function PromotionCard({
  campaign,
  busy,
  onActivate,
  onInspect,
}: PromotionCardProps) {
  const rewardLabel =
    campaign.reward_type === "PERCENT"
      ? `${Number(campaign.reward_value).toFixed(0)}% up to $${Number(campaign.maximum_reward).toFixed(0)}`
      : `$${Number(campaign.reward_value).toFixed(2)} ${campaign.currency}`;

  return (
    <div className="flex flex-col justify-between rounded-xl border border-borderSubtle bg-obsidianPanel p-4 transition hover:border-gold/35">
      <div className="space-y-2">
        <div className="flex items-start justify-between gap-2">
          <span className="rounded bg-white/5 px-2 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-champagne">
            {campaign.promotion_type.replace(/_/g, " ")}
          </span>
          <StatusBadge
            label={campaign.is_eligible ? "Eligible" : "Claimed"}
            variant={campaign.is_eligible ? "success" : "neutral"}
          />
        </div>
        <h3 className="text-sm font-semibold text-white">{campaign.campaign_name}</h3>
        <p className="text-xs text-textSecondary">{campaign.description}</p>
        <p className="font-mono text-xs font-semibold text-gold">{rewardLabel}</p>
      </div>

      <div className="mt-4 flex items-center justify-between gap-2 border-t border-borderSubtle pt-3">
        <button
          type="button"
          onClick={() => onInspect(campaign)}
          className="text-xs font-medium text-textSecondary hover:text-white"
        >
          Details &amp; Terms
        </button>
        {campaign.activation_requirement !== "PROMO_CODE" &&
          campaign.activation_requirement !== "REFERRAL_QUALIFICATION" && (
            <PrimaryButton
              type="button"
              disabled={busy || !campaign.is_eligible}
              onClick={() => onActivate(campaign.id)}
            >
              {campaign.is_eligible ? "Activate" : "Claimed"}
            </PrimaryButton>
          )}
      </div>
    </div>
  );
}
