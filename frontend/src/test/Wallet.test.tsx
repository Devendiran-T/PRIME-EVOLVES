import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { WalletPage } from "../pages/Wallet/WalletPage";
import { walletService } from "../services/walletService";
import { useAuthStore } from "../stores/useAuthStore";
import type { WalletAnalytics, WalletSummary, WalletTransactionListResponse } from "../types/wallet";

const MOCK_SUMMARY: WalletSummary = {
  wallet: {
    id: 1,
    user_id: 10,
    account_id: 20,
    account_number: "DEMO-10-ABCD1234",
    account_type: "DEMO",
    currency: "USD",
    initial_balance: "10000.00000000",
    current_balance: "10250.00000000",
    available_balance: "10050.00000000",
    reserved_balance: "200.00000000",
    total_profit: "450.00000000",
    total_loss: "200.00000000",
    net_pnl: "250.00000000",
    status: "ACTIVE",
    real_funding_enabled: false,
    created_at: "2026-12-01T10:00:00Z",
    updated_at: "2026-12-06T12:00:00Z",
  },
  total_credits: "10450.00000000",
  total_debits: "200.00000000",
  total_reserved: "200.00000000",
  total_released: "200.00000000",
  total_profit: "450.00000000",
  total_loss: "200.00000000",
  net_pnl: "250.00000000",
  open_trades_count: 1,
  reset_count: 0,
  can_reset: false,
  reset_block_reason: "Cannot reset virtual demo balance while open trades are active.",
  reconciled: true,
  reconciliation_delta: "0.00000000",
};

const MOCK_TXS: WalletTransactionListResponse = {
  items: [
    {
      id: 101,
      wallet_id: 1,
      transaction_reference: "PRF-123456ABCDEF",
      transaction_type: "DEMO_TRADE_PROFIT",
      amount: "85.00000000",
      previous_balance: "10000.00000000",
      new_balance: "10085.00000000",
      status: "COMPLETED",
      related_trade_id: 77,
      description: "Demo trade profit +85.00 USD on EUR/USD",
      metadata_json: { symbol: "EUR/USD" },
      created_at: "2026-12-06T11:30:00Z",
    },
  ],
  total: 1,
  page: 1,
  page_size: 10,
  total_pages: 1,
};

const MOCK_ANALYTICS: WalletAnalytics = {
  range: "30d",
  currency: "USD",
  current_balance: "10250.00000000",
  available_balance: "10050.00000000",
  reserved_balance: "200.00000000",
  total_credits: "10450.00000000",
  total_reserved_volume: "200.00000000",
  total_profits: "450.00000000",
  total_losses: "200.00000000",
  net_pnl: "250.00000000",
  transaction_count: 1,
  history: [
    {
      timestamp: "2026-12-06T11:30:00Z",
      balance: "10085.00000000",
      available_balance: "10085.00000000",
      reserved_balance: "0.00000000",
      transaction_type: "DEMO_TRADE_PROFIT",
      transaction_reference: "PRF-123456ABCDEF",
    },
  ],
};

function renderWallet() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter>
        <WalletPage />
      </MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRIME EVOLVES Wallet Dashboard", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    useAuthStore.setState({ user: null, accessToken: null, isInitializing: false });
    vi.spyOn(walletService, "getSummary").mockResolvedValue(MOCK_SUMMARY);
    vi.spyOn(walletService, "listTransactions").mockResolvedValue(MOCK_TXS);
    vi.spyOn(walletService, "getAnalytics").mockResolvedValue(MOCK_ANALYTICS);
  });

  it("renders balance card, summary cards, and ledger transactions", async () => {
    renderWallet();
    expect(await screen.findByText(/PRIME EVOLVES Wallet/i)).toBeInTheDocument();
    expect(await screen.findByText(/DEMO-10-ABCD1234/i)).toBeInTheDocument();
    expect(screen.getAllByText(/PRF-123456ABCDEF/i).length).toBeGreaterThan(0);
    expect(screen.getByText(/Reconciled/i)).toBeInTheDocument();
  });

  it("opens transaction details modal and demo reset dialog", async () => {
    renderWallet();
    const detailsBtns = await screen.findAllByRole("button", { name: /Details/i });
    fireEvent.click(detailsBtns[0]);
    expect(await screen.findByText(/Transaction Details/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /^Close$/i }));

    fireEvent.click(screen.getByRole("button", { name: /Reset Demo Balance/i }));
    expect(
      await screen.findByText(/Cannot reset virtual demo balance while open trades are active/i)
    ).toBeInTheDocument();
  });

  it("triggers PDF and CSV statement export calls", async () => {
    const exportSpy = vi
      .spyOn(walletService, "exportStatement")
      .mockResolvedValue(new Blob(["test"], { type: "application/pdf" }));
    Object.defineProperty(URL, "createObjectURL", {
      writable: true,
      value: vi.fn(() => "blob:mock"),
    });
    Object.defineProperty(URL, "revokeObjectURL", {
      writable: true,
      value: vi.fn(),
    });

    renderWallet();
    const pdfBtn = await screen.findByRole("button", { name: /Download PDF/i });
    const csvBtn = screen.getByRole("button", { name: /Download CSV/i });

    fireEvent.click(pdfBtn);
    await waitFor(() =>
      expect(exportSpy).toHaveBeenCalledWith(
        expect.objectContaining({ format: "PDF" })
      )
    );

    fireEvent.click(csvBtn);
    await waitFor(() =>
      expect(exportSpy).toHaveBeenCalledWith(
        expect.objectContaining({ format: "CSV" })
      )
    );
  });
});
