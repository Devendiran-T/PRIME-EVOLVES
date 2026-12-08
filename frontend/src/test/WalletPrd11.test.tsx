import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TransactionDetailsModal } from "../components/wallet/TransactionDetailsModal";
import { WalletPage } from "../pages/Wallet/WalletPage";
import { walletService } from "../services/walletService";

function renderWithQuery(ui: React.ReactNode) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 11 Wallet & Double-Entry Ledger UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(walletService, "getSummary").mockResolvedValue({
      wallet: {
        id: 1,
        user_id: 1,
        account_id: 10,
        account_number: "DEMO-1-001",
        account_type: "DEMO",
        currency: "USD",
        initial_balance: "10000.00",
        current_balance: "10000.00",
        available_balance: "10000.00",
        reserved_balance: "0.00",
        total_profit: "0.00",
        total_loss: "0.00",
        net_pnl: "0.00",
        status: "ACTIVE",
        real_funding_enabled: false,
        created_at: new Date().toISOString(),
        updated_at: new Date().toISOString(),
      },
      total_credits: "10000.00",
      total_debits: "0.00",
      total_reserved: "0.00",
      total_released: "0.00",
      total_profit: "0.00",
      total_loss: "0.00",
      net_pnl: "0.00",
      open_trades_count: 0,
      reset_count: 0,
      can_reset: true,
      reset_block_reason: null,
      reconciled: true,
      reconciliation_delta: "0.00",
    });
    vi.spyOn(walletService, "getAnalytics").mockResolvedValue({
      range: "30d",
      currency: "USD",
      current_balance: "10000.00",
      available_balance: "10000.00",
      reserved_balance: "0.00",
      total_credits: "10000.00",
      total_reserved_volume: "0.00",
      total_profits: "0.00",
      total_losses: "0.00",
      net_pnl: "0.00",
      transaction_count: 1,
      history: [],
    });
    vi.spyOn(walletService, "listTransactions").mockResolvedValue({
      items: [],
      total: 0,
      page: 1,
      page_size: 10,
      total_pages: 1,
    });
    vi.spyOn(walletService, "getWalletReconciliation").mockResolvedValue({
      wallet_id: 1,
      status: "MATCHED",
      journal_total_debits: "10000.00",
      journal_total_credits: "10000.00",
      journals_balanced: true,
      delta: "0.00",
    });
  });

  it("renders DEMO FUNDS label, reconciliation status, and isolated inactive LIVE WALLET view", async () => {
    renderWithQuery(<WalletPage />);

    expect(
      await screen.findByText(/DEMO FUNDS — VIRTUAL BALANCE/i)
    ).toBeInTheDocument();
    expect(await screen.findByText("MATCHED")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /LIVE WALLET/i }));
    expect(
      await screen.findByText(/Live Wallet Inactive — Authorization Required/i)
    ).toBeInTheDocument();
  });

  it("displays double-entry debit and credit lines in TransactionDetailsModal", async () => {
    vi.spyOn(walletService, "getTransactionLedger").mockResolvedValue({
      transaction_id: 5,
      transaction_reference: "INIT-ABC123",
      journal: {
        id: 2,
        journal_reference: "JRN-XYZ999",
        status: "POSTED",
        posted_at: new Date().toISOString(),
      },
      debit_entries: [
        {
          id: 1,
          account_code: "SYSTEM_VIRTUAL_TREASURY",
          account_name: "Treasury",
          debit_amount: "10000.00",
          credit_amount: "0.00",
          currency_code: "USD",
        },
      ],
      credit_entries: [
        {
          id: 2,
          account_code: "AVAILABLE_DEMO",
          account_name: "Available Demo",
          debit_amount: "0.00",
          credit_amount: "10000.00",
          currency_code: "USD",
        },
      ],
    });

    renderWithQuery(
      <TransactionDetailsModal
        transaction={{
          id: 5,
          wallet_id: 1,
          transaction_reference: "INIT-ABC123",
          transaction_type: "INITIAL_DEMO_CREDIT",
          amount: "10000.00",
          previous_balance: "0.00",
          new_balance: "10000.00",
          status: "COMPLETED",
          related_trade_id: null,
          description: "Initial virtual DEMO credit",
          metadata_json: null,
          created_at: new Date().toISOString(),
        }}
        onClose={vi.fn()}
      />
    );

    expect(
      await screen.findByText(/Double-Entry Journal: JRN-XYZ999/i)
    ).toBeInTheDocument();
    expect(screen.getByText(/DR SYSTEM_VIRTUAL_TREASURY: 10000\.00 USD/i)).toBeInTheDocument();
    expect(screen.getByText(/CR AVAILABLE_DEMO: 10000\.00 USD/i)).toBeInTheDocument();
  });
});
