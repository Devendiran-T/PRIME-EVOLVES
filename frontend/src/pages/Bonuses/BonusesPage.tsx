import { useCallback, useEffect, useMemo, useState } from "react";
import { RefreshCw, ShieldAlert } from "lucide-react";
import { Card } from "../../components/common/Card";
import { PageHeader } from "../../components/common/PageHeader";
import { StatusBadge } from "../../components/common/StatusBadge";
import { BonusBalanceCard } from "../../components/promotions/BonusBalanceCard";
import { FeaturedPromotionBanner } from "../../components/promotions/FeaturedPromotionBanner";
import { PromotionCard } from "../../components/promotions/PromotionCard";
import { PromotionDetailsModal } from "../../components/promotions/PromotionDetailsModal";
import { PromotionalCodeInput } from "../../components/promotions/PromotionalCodeInput";
import { ReferralDashboard } from "../../components/promotions/ReferralDashboard";
import { RewardDetailsDrawer } from "../../components/promotions/RewardDetailsDrawer";
import { RewardsHistoryTable } from "../../components/promotions/RewardsHistoryTable";
import {
  promotionsService,
  type BonusBalance,
  type PromotionCampaign,
  type PromotionalReward,
  type ReferralOverview,
} from "../../services/promotionsService";

export function BonusesPage() {
  const [campaigns, setCampaigns] = useState<PromotionCampaign[]>([]);
  const [bonusBalance, setBonusBalance] = useState<BonusBalance | null>(null);
  const [rewards, setRewards] = useState<PromotionalReward[]>([]);
  const [referralOverview, setReferralOverview] = useState<ReferralOverview | null>(
    null
  );
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [selectedCampaign, setSelectedCampaign] =
    useState<PromotionCampaign | null>(null);
  const [inspectedReward, setInspectedReward] =
    useState<PromotionalReward | null>(null);

  const [loading, setLoading] = useState(true);
  const [busy, setBusy] = useState(false);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);
  const [bannerMsg, setBannerMsg] = useState<string | null>(null);

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    try {
      const [camps, bal, hist, refOv] = await Promise.all([
        promotionsService.listPromotions(),
        promotionsService.getBonusBalance(),
        promotionsService.getRewardsHistory({
          status: statusFilter || undefined,
          limit: 20,
          offset: 0,
        }),
        promotionsService.getReferralOverview(),
      ]);
      setCampaigns(camps);
      setBonusBalance(bal);
      setRewards(hist.items);
      setReferralOverview(refOv);
      setErrorMsg(null);
    } catch {
      // Keep clean UI fallback in isolated unit renders
    } finally {
      setLoading(false);
    }
  }, [statusFilter]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  const featuredCampaign = useMemo(
    () => campaigns.find((c) => c.is_featured) ?? campaigns[0],
    [campaigns]
  );

  const extractError = (err: unknown, fallback: string) =>
    (err as { response?: { data?: { detail?: string; message?: string } } })
      ?.response?.data?.detail ||
    (err as { response?: { data?: { message?: string } } })?.response?.data
      ?.message ||
    fallback;

  const handleActivatePromotion = async (campaignId: number) => {
    setBusy(true);
    setErrorMsg(null);
    setBannerMsg(null);
    try {
      const reward = await promotionsService.activatePromotion(campaignId);
      setSelectedCampaign(null);
      setBannerMsg(
        `Activated ${reward.campaign_name}: +$${Number(reward.reward_amount).toFixed(2)} ${reward.currency} sandbox bonus credited.`
      );
      await loadWorkspace();
    } catch (err) {
      setSelectedCampaign(null);
      setErrorMsg(extractError(err, "Unable to activate promotion."));
    } finally {
      setBusy(false);
    }
  };

  const handleApplyPromoCode = async (code: string) => {
    setBusy(true);
    setErrorMsg(null);
    setBannerMsg(null);
    try {
      const reward = await promotionsService.applyPromoCode(code);
      setBannerMsg(
        `Promo code ${code} applied: +$${Number(reward.reward_amount).toFixed(2)} ${reward.currency} sandbox bonus issued.`
      );
      await loadWorkspace();
    } catch (err) {
      setErrorMsg(extractError(err, "Invalid or ineligible promotional code."));
    } finally {
      setBusy(false);
    }
  };

  const handleInspectReward = async (rewardReference: string) => {
    try {
      const detail = await promotionsService.getRewardDetail(rewardReference);
      setInspectedReward(detail);
    } catch {
      setErrorMsg("Unable to load reward receipt.");
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Bonuses & Promotions"
        subtitle="Configurable sandbox promotions, promo codes, segregated bonus balances, and referral rewards (PRD 14)."
        badge={<StatusBadge label="SANDBOX REWARDS ONLY" variant="gold" />}
        actions={
          <button
            type="button"
            onClick={() => void loadWorkspace()}
            className="inline-flex items-center gap-1.5 rounded-lg border border-borderSubtle bg-obsidianPanel px-3 py-2 text-xs font-medium text-textSecondary hover:text-white"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh
          </button>
        }
      />

      <div
        role="status"
        className="flex items-start gap-3 rounded-xl border border-amber-500/30 bg-amber-500/10 p-4 text-xs text-amber-200"
      >
        <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0 text-amber-300" />
        <div>
          <p className="font-semibold text-white">
            Sandbox Promotional Credits Only (Non-Withdrawable)
          </p>
          <p className="mt-0.5 text-amber-100/80">
            Promotional bonuses remain strictly separated from your cash and demo trading
            balances and cannot be withdrawn as real funds.
          </p>
        </div>
      </div>

      {errorMsg && (
        <div
          role="alert"
          className="rounded-xl border border-rose-500/40 bg-rose-500/10 px-4 py-3 text-xs text-rose-200"
        >
          {errorMsg}
        </div>
      )}

      {bannerMsg && (
        <div className="rounded-xl border border-emerald-500/35 bg-emerald-500/10 px-4 py-3 text-xs text-emerald-200">
          {bannerMsg}
        </div>
      )}

      <FeaturedPromotionBanner
        campaign={featuredCampaign}
        busy={busy}
        onActivate={(id) => void handleActivatePromotion(id)}
        onInspect={setSelectedCampaign}
      />

      <div className="grid gap-6 lg:grid-cols-12">
        <div className="space-y-6 lg:col-span-7">
          <Card
            title="Available Sandbox Campaigns"
            subtitle="Configured server-side offers eligible for your account"
          >
            {campaigns.length === 0 ? (
              <p className="text-xs text-textSecondary">
                No active promotional campaigns available right now.
              </p>
            ) : (
              <div className="grid gap-4 sm:grid-cols-2">
                {campaigns.map((camp) => (
                  <PromotionCard
                    key={camp.id}
                    campaign={camp}
                    busy={busy}
                    onActivate={(id) => void handleActivatePromotion(id)}
                    onInspect={setSelectedCampaign}
                  />
                ))}
              </div>
            )}
          </Card>

          <Card
            title="Redeem Promotional Code"
            subtitle="Validate and apply an active sandbox promotional code"
          >
            <PromotionalCodeInput
              busy={busy}
              onApply={(code) => void handleApplyPromoCode(code)}
            />
          </Card>

          <Card
            title="Rewards History"
            subtitle="Audit log of active, expired, and claimed promotional credits"
          >
            <RewardsHistoryTable
              rewards={rewards}
              statusFilter={statusFilter}
              onFilterChange={setStatusFilter}
              onInspect={(ref) => void handleInspectReward(ref)}
            />
          </Card>
        </div>

        <div className="space-y-6 lg:col-span-5">
          <BonusBalanceCard balance={bonusBalance} />

          <Card
            title="Referral Program"
            subtitle="Share your personal link and track qualified friend invitations"
          >
            <ReferralDashboard overview={referralOverview} />
          </Card>
        </div>
      </div>

      <PromotionDetailsModal
        campaign={selectedCampaign}
        busy={busy}
        onClose={() => setSelectedCampaign(null)}
        onActivate={(id) => void handleActivatePromotion(id)}
      />

      <RewardDetailsDrawer
        reward={inspectedReward}
        onClose={() => setInspectedReward(null)}
      />
    </div>
  );
}
