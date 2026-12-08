import { apiClient } from "./apiClient";

export interface PromotionCampaign {
  id: number;
  campaign_name: string;
  campaign_code: string;
  description: string;
  promotion_type: string;
  reward_type: string;
  reward_value: string;
  maximum_reward: string;
  currency: string;
  minimum_qualifying_amount: string;
  activation_requirement: string;
  start_at: string;
  end_at: string;
  per_user_limit: number;
  user_claim_count: number;
  is_eligible: boolean;
  eligibility_reason: string | null;
  terms_version: string;
  terms_text: string;
  status: string;
  environment: string;
  is_featured: boolean;
}

export interface PromotionalReward {
  id: number;
  reward_reference: string;
  campaign_id: number;
  campaign_name: string;
  promotion_type: string;
  reward_amount: string;
  currency: string;
  reward_status: string;
  progress_current: string;
  progress_required: string;
  completion_percent: string;
  is_withdrawable: boolean;
  environment: string;
  issued_at: string;
  expiry_at: string;
  terms_version: string;
  terms_text?: string;
}

export interface BonusBalance {
  environment: string;
  production_promotions_enabled: boolean;
  currency: string;
  total_promotional_credits: string;
  active_bonus_balance: string;
  locked_bonus_balance: string;
  expired_bonus_balance: string;
  completed_bonus_balance: string;
  is_withdrawable: boolean;
  cash_balance_isolated: boolean;
  demo_balance_isolated: boolean;
}

export interface ReferralAttributionItem {
  id: number;
  referred_user_id: number;
  attribution_status: string;
  qualifying_status: string;
  reward_amount: string | null;
  reward_status: string | null;
  created_at: string;
}

export interface ReferralOverview {
  referral_code: string;
  referral_link: string;
  total_invitations: number;
  registered_referrals: number;
  eligible_referrals: number;
  pending_referrals: number;
  total_referral_rewards: string;
  currency: string;
  history: ReferralAttributionItem[];
}

export const promotionsService = {
  async listPromotions(): Promise<PromotionCampaign[]> {
    const res = await apiClient.get<PromotionCampaign[]>("/promotions");
    return res.data;
  },

  async activatePromotion(promotionId: number): Promise<PromotionalReward> {
    const res = await apiClient.post<PromotionalReward>(
      `/promotions/${promotionId}/activate`
    );
    return res.data;
  },

  async applyPromoCode(code: string): Promise<PromotionalReward> {
    const res = await apiClient.post<PromotionalReward>("/promotions/codes/apply", {
      code,
    });
    return res.data;
  },

  async getBonusBalance(): Promise<BonusBalance> {
    const res = await apiClient.get<BonusBalance>("/promotions/bonus-balance");
    return res.data;
  },

  async getRewardsHistory(params?: {
    status?: string;
    limit?: number;
    offset?: number;
  }): Promise<{ items: PromotionalReward[]; total: number }> {
    const res = await apiClient.get<{ items: PromotionalReward[]; total: number }>(
      "/promotions/history",
      { params }
    );
    return res.data;
  },

  async getRewardDetail(rewardReference: string): Promise<PromotionalReward> {
    const res = await apiClient.get<PromotionalReward>(
      `/promotions/rewards/${encodeURIComponent(rewardReference)}`
    );
    return res.data;
  },

  async getReferralOverview(): Promise<ReferralOverview> {
    const res = await apiClient.get<ReferralOverview>("/referrals/overview");
    return res.data;
  },
};
