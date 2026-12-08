import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DepositPage } from "../pages/Wallet/DepositPage";
import { depositService } from "../services/depositService";

vi.mock("../hooks/useWallet", () => ({
  useWallet: () => ({
    balance: 10000,
    currency: "USD",
    refresh: vi.fn(),
  }),
}));

vi.mock("../stores/useAuthStore", () => ({
  useAuthStore: () => ({
    demoAccount: {
      real_trading_enabled: false,
      balance: 10000,
      currency: "USD",
    },
  }),
}));

describe("PRD 12 DepositPage Sandbox Gateway", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(depositService, "getPaymentMethods").mockResolvedValue([
      {
        id: 1,
        method_code: "SANDBOX_CARD",
        display_name: "Sandbox Card Checkout (Visa / Mastercard Test)",
        method_type: "CARD",
        provider_code: "SANDBOX_PAY",
        environment: "SANDBOX",
        supported_currencies: ["USD", "EUR"],
        min_amount: "10.00",
        max_amount: "10000.00",
        fee_type: "PERCENT",
        fee_value: "0.0000",
        processing_time_label: "Instant (Sandbox)",
        is_enabled: true,
      },
    ]);
    vi.spyOn(depositService, "getLimits").mockResolvedValue({
      environment: "SANDBOX",
      production_deposits_enabled: false,
      sandbox_payment_enabled: true,
      kyc_status: "INCOMPLETE",
      daily_limit: "50000.00",
      daily_used: "0.00",
      daily_remaining: "50000.00",
      daily_count_limit: 25,
      daily_count_used: 0,
      supported_settlement_currencies: ["USD"],
    });
    vi.spyOn(depositService, "getSandboxWallet").mockResolvedValue({
      wallet_reference: "SBX-WLT-1-ABC123",
      environment: "SANDBOX",
      is_production: false,
      currency: "USD",
      available_balance: "0.00",
      pending_balance: "0.00",
      total_deposited: "0.00",
    });
    vi.spyOn(depositService, "getHistory").mockResolvedValue({
      items: [],
      total: 0,
    });
  });

  it("renders sandbox mode, preserves disabled real-money button, and completes sandbox checkout", async () => {

    vi.spyOn(depositService, "createDeposit").mockResolvedValue({
      id: 1,
      deposit_reference: "DEP-20261208-AAA111",
      payment_method_code: "SANDBOX_CARD",
      payment_method_name: "Sandbox Card Checkout (Visa / Mastercard Test)",
      provider_code: "SANDBOX_PAY",
      environment: "SANDBOX",
      requested_amount: "250.00",
      fee_amount: "0.00",
      net_amount: "250.00",
      requested_currency: "USD",
      settlement_currency: "USD",
      exchange_rate: "1.000000",
      credited_amount: "0.00",
      status: "PENDING_PAYMENT",
      is_credited: false,
      provider_session_id: "sbx_sess_test123",
      provider_transaction_id: null,
      checkout_url: "http://localhost:5173/deposit?sandbox_session=sbx_sess_test123",
      failure_reason: null,
      expires_at: null,
      confirmed_at: null,
      credited_at: null,
      created_at: new Date().toISOString(),
    });

    vi.spyOn(depositService, "completeSandboxCheckout").mockResolvedValue({
      received: true,
      duplicate: false,
      deposit_reference: "DEP-20261208-AAA111",
      status: "CREDITED",
      message: "Deposit verified and credited to sandbox wallet.",
    });

    vi.spyOn(depositService, "getDepositDetail").mockResolvedValue({
      id: 1,
      deposit_reference: "DEP-20261208-AAA111",
      payment_method_code: "SANDBOX_CARD",
      payment_method_name: "Sandbox Card Checkout (Visa / Mastercard Test)",
      provider_code: "SANDBOX_PAY",
      environment: "SANDBOX",
      requested_amount: "250.00",
      fee_amount: "0.00",
      net_amount: "250.00",
      requested_currency: "USD",
      settlement_currency: "USD",
      exchange_rate: "1.000000",
      credited_amount: "250.00",
      status: "CREDITED",
      is_credited: true,
      provider_session_id: "sbx_sess_test123",
      provider_transaction_id: "sbx_tx_999",
      checkout_url: null,
      failure_reason: null,
      expires_at: null,
      confirmed_at: new Date().toISOString(),
      credited_at: new Date().toISOString(),
      created_at: new Date().toISOString(),
      status_history: [],
    });

    render(
      <MemoryRouter>
        <DepositPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("SANDBOX MODE ACTIVE")).toBeInTheDocument();
    });

    expect(
      screen.getByRole("button", { name: /Deposit Disabled \(Demo Mode Active\)/i })
    ).toBeDisabled();

    const startBtn = screen.getByRole("button", { name: /Start Sandbox Checkout/i });
    fireEvent.click(startBtn);

    await waitFor(() => {
      expect(screen.getByText(/Sandbox Gateway Checkout Session/i)).toBeInTheDocument();
    });

    const simBtn = screen.getByRole("button", { name: /Simulate Payment Success/i });
    fireEvent.click(simBtn);

    await waitFor(() => {
      expect(
        screen.getByText(/Deposit verified and credited to sandbox wallet\./i)
      ).toBeInTheDocument();
    });
  });
});
