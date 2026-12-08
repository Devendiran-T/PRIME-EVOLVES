import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { WithdrawPage } from "../pages/Wallet/WithdrawPage";
import { withdrawalService } from "../services/withdrawalService";

vi.mock("../hooks/useWallet", () => ({
  useWallet: () => ({
    summaryQuery: {
      data: {
        wallet: {
          available_balance: "10000.00",
          reserved_balance: "0.00",
          currency: "USD",
        },
      },
    },
  }),
}));

describe("PRD 13 WithdrawPage Sandbox Payout System", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(withdrawalService, "getOverview").mockResolvedValue({
      environment: "SANDBOX",
      production_withdrawals_enabled: false,
      sandbox_payout_enabled: true,
      wallet_reference: "SBX-WLT-1-TEST",
      currency: "USD",
      available_balance: "250.00",
      eligible_balance: "250.00",
      pending_withdrawal_amount: "0.00",
      demo_balance_isolated: true,
      kyc_status: "INCOMPLETE",
      daily_limit: "10000.00",
      daily_used: "0.00",
      daily_remaining: "10000.00",
      monthly_limit: "50000.00",
      monthly_used: "0.00",
      monthly_remaining: "50000.00",
    });

    vi.spyOn(withdrawalService, "getMethods").mockResolvedValue([
      {
        id: 1,
        method_code: "SANDBOX_BANK_PAYOUT",
        method_name: "Sandbox Bank Transfer (ACH / SEPA Test)",
        category: "BANK_TRANSFER",
        provider_code: "SANDBOX_PAY",
        environment: "SANDBOX",
        supported_currencies: ["USD", "EUR"],
        minimum_amount: "20.00",
        maximum_amount: "10000.00",
        fee_configuration: { type: "FLAT", value: "2.00" },
        processing_time: "1–2 mins (Sandbox)",
        verification_required: true,
        is_enabled: true,
      },
    ]);

    vi.spyOn(withdrawalService, "getDestinations").mockResolvedValue([
      {
        id: 10,
        method_id: 1,
        method_code: "SANDBOX_BANK_PAYOUT",
        method_name: "Sandbox Bank Transfer (ACH / SEPA Test)",
        destination_type: "BANK_TRANSFER",
        account_holder_name: "Jane Doe",
        masked_destination: "Prime Test Bank ••••7890 (USD)",
        currency: "USD",
        country: "US",
        verification_status: "VERIFIED",
        verification_reference: "sbx_vfy_123",
        verified_at: new Date().toISOString(),
        is_default: true,
        is_active: true,
        created_at: new Date().toISOString(),
      },
    ]);

    vi.spyOn(withdrawalService, "getHistory").mockResolvedValue({
      items: [],
      total: 0,
    });
  });

  it("renders sandbox overview, preserves disabled real-money button, and submits via confirmation modal", async () => {
    vi.spyOn(withdrawalService, "createWithdrawal").mockResolvedValue({
      id: 1,
      withdrawal_reference: "WDR-20261208-TEST01",
      method_code: "SANDBOX_BANK_PAYOUT",
      method_name: "Sandbox Bank Transfer (ACH / SEPA Test)",
      provider_code: "SANDBOX_PAY",
      environment: "SANDBOX",
      payout_destination_id: 10,
      masked_destination: "Prime Test Bank ••••7890 (USD)",
      requested_amount: "50.00",
      currency: "USD",
      fee_amount: "2.00",
      final_payout_amount: "48.00",
      status: "PROCESSING",
      reservation_state: "RESERVED",
      provider_payout_reference: "sbx_po_test123",
      review_reason: null,
      failure_reason: null,
      requested_at: new Date().toISOString(),
      approved_at: new Date().toISOString(),
      completed_at: null,
      created_at: new Date().toISOString(),
    });

    vi.spyOn(withdrawalService, "getDetail").mockResolvedValue({
      id: 1,
      withdrawal_reference: "WDR-20261208-TEST01",
      method_code: "SANDBOX_BANK_PAYOUT",
      method_name: "Sandbox Bank Transfer (ACH / SEPA Test)",
      provider_code: "SANDBOX_PAY",
      environment: "SANDBOX",
      payout_destination_id: 10,
      masked_destination: "Prime Test Bank ••••7890 (USD)",
      requested_amount: "50.00",
      currency: "USD",
      fee_amount: "2.00",
      final_payout_amount: "48.00",
      status: "PROCESSING",
      reservation_state: "RESERVED",
      provider_payout_reference: "sbx_po_test123",
      review_reason: null,
      failure_reason: null,
      requested_at: new Date().toISOString(),
      approved_at: new Date().toISOString(),
      completed_at: null,
      created_at: new Date().toISOString(),
      status_history: [],
    });

    render(
      <MemoryRouter>
        <WithdrawPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("SANDBOX PAYOUT MODE")).toBeInTheDocument();
    });

    expect(
      screen.getByRole("button", { name: /Withdrawal Disabled \(Demo Mode Active\)/i })
    ).toBeDisabled();

    const continueBtn = screen.getByRole("button", {
      name: /Continue to Confirmation/i,
    });
    await waitFor(() => expect(continueBtn).not.toBeDisabled());
    fireEvent.click(continueBtn);

    await waitFor(() => {
      expect(screen.getByText(/Confirm Sandbox Withdrawal/i)).toBeInTheDocument();
    });

    const confirmBtn = screen.getByRole("button", {
      name: /Confirm & Submit Request/i,
    });
    fireEvent.click(confirmBtn);

    await waitFor(() => {
      expect(
        screen.getByText(/Withdrawal WDR-20261208-TEST01 submitted/i)
      ).toBeInTheDocument();
    });
  });
});
