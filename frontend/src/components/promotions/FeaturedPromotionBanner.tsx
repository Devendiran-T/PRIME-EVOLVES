import { Sparkles } from "lucide-react";
import { PrimaryButton } from "../common/PrimaryButton";
import type { PromotionCampaign } from "../../services/promotionsService";

interface FeaturedPromotionBannerProps {
  campaign: PromotionCampaign | undefined;
  busy: boolean;
  onActivate: (campaignId: number) => void;
  onInspect: (campaign: PromotionCampaign) => void;
}

export function FeaturedPromotionBanner({
  campaign,
  busy,
  onActivate,
  onInspect,
}: FeaturedPromotionBannerProps) {
  if (!campaign) return null;

  return (
    <div className="rounded-2xl border border-gold/40 bg-gradient-to-r from-obsidianCard via-obsidianPanel to-gold/10 p-5">
      <div className="flex flex-col gap-4 sm:flex-row sm:items-center sm:justify-between">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 rounded-full border border-gold/30 bg-gold/10 px-2.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider text-champagne">
            <Sparkles className="h-3 w-3" />
            Featured Offer • {campaign.environment}
          </div>
          <h2 className="text-lg font-bold text-white">{campaign.campaign_name}</h2>
          <p className="max-w-xl text-xs text-textSecondary">
            {campaign.description}
          </p>
          <p className="text-[11px] text-textSecondary">
            Valid until {new Date(campaign.end_at).toLocaleDateString()} • Terms{" "}
            {campaign.terms_version}
          </p>
        </div>

        <div className="flex shrink-0 flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => onInspect(campaign)}
            className="rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-xs font-medium text-white hover:border-gold/40"
          >
            View Terms
          </button>
          <PrimaryButton
            type="button"
            disabled={busy || !campaign.is_eligible}
            onClick={() => onActivate(campaign.id)}
          >
            {campaign.is_eligible ? "Activate Offer" : "Already Claimed"}
          </PrimaryButton>
        </div>
      </div>
    </div>
  );
}
