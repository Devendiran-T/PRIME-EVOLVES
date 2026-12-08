import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { BonusesPage } from "../pages/Bonuses/BonusesPage";
import { promotionsService } from "../services/promotionsService";

describe("PRD 14 Bonuses & Promotions Page", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(promotionsService, "listPromotions").mockResolvedValue([
      {
        id: 1,
        campaign_name: "Welcome Sandbox Bonus",
        campaign_code: "WELCOME_SANDBOX_100",
        description: "One-time $100.00 sandbox bonus.",
        promotion_type: "WELCOME",
        reward_type: "FIXED",
        reward_value: "100.0000",
        maximum_reward: "100.00",
        currency: "USD",
        minimum_qualifying_amount: "0.00",
        activation_requirement: "MANUAL_ACTIVATE",
        start_at: new Date().toISOString(),
        end_at: new Date(Date.now() + 86400000).toISOString(),
        per_user_limit: 1,
        user_claim_count: 0,
        is_eligible: true,
        eligibility_reason: null,
        terms_version: "v1.0-sandbox",
        terms_text: "Sandbox only.",
        status: "ACTIVE",
        environment: "SANDBOX",
        is_featured: true,
      },
    ]);
    vi.spyOn(promotionsService, "getBonusBalance").mockResolvedValue({
      environment: "SANDBOX",
      production_promotions_enabled: false,
      currency: "USD",
      total_promotional_credits: "0.00",
      active_bonus_balance: "0.00",
      locked_bonus_balance: "0.00",
      expired_bonus_balance: "0.00",
      completed_bonus_balance: "0.00",
      is_withdrawable: false,
      cash_balance_isolated: true,
      demo_balance_isolated: true,
    });
    vi.spyOn(promotionsService, "getRewardsHistory").mockResolvedValue({
      items: [],
      total: 0,
    });
    vi.spyOn(promotionsService, "getReferralOverview").mockResolvedValue({
      referral_code: "PE-1-ABC123",
      referral_link: "http://localhost:5173/register?ref=PE-1-ABC123",
      total_invitations: 0,
      registered_referrals: 0,
      eligible_referrals: 0,
      pending_referrals: 0,
      total_referral_rewards: "0.00",
      currency: "USD",
      history: [],
    });
  });

  it("renders sandbox campaigns, referral code, and applies promo code", async () => {
    vi.spyOn(promotionsService, "applyPromoCode").mockResolvedValue({
      id: 10,
      reward_reference: "RWD-20261208-CODE01",
      campaign_id: 3,
      campaign_name: "Promotional Code Campaign",
      promotion_type: "PROMO_CODE",
      reward_amount: "50.00",
      currency: "USD",
      reward_status: "ACTIVE",
      progress_current: "0.00",
      progress_required: "0.00",
      completion_percent: "100.00",
      is_withdrawable: false,
      environment: "SANDBOX",
      issued_at: new Date().toISOString(),
      expiry_at: new Date(Date.now() + 86400000).toISOString(),
      terms_version: "v1.0-sandbox",
    });

    render(
      <MemoryRouter>
        <BonusesPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("SANDBOX REWARDS ONLY")).toBeInTheDocument();
    });

    expect(screen.getByText("PE-1-ABC123")).toBeInTheDocument();

    const input = screen.getByLabelText("Promo code");
    fireEvent.change(input, { target: { value: "PRIMEWELCOME" } });
    fireEvent.click(screen.getByRole("button", { name: /Apply Code/i }));

    await waitFor(() => {
      expect(screen.getByText(/Promo code PRIMEWELCOME applied/i)).toBeInTheDocument();
    });
  });
});
