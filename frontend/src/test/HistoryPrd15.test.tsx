import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { HistoryPage } from "../pages/History/HistoryPage";
import { historyService } from "../services/historyService";

describe("PRD 15 History & Activity Center", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    vi.spyOn(historyService, "getOverview").mockResolvedValue({
      total_trades: 2,
      open_trades: 1,
      completed_trades: 1,
      winning_trades: 1,
      losing_trades: 0,
      net_trading_result: "82.00",
      total_deposits: "250.00",
      total_withdrawals: "50.00",
      total_rewards: "150.00",
      currency: "USD",
    });
    vi.spyOn(historyService, "getTrades").mockResolvedValue({
      items: [
        {
          id: 1,
          public_trade_id: "TRD-WIN-100",
          account_type: "DEMO",
          asset_id: 1,
          asset_symbol: "EUR/USD",
          asset_name: "Euro / US Dollar",
          asset_class: "Forex",
          market_type: "OTC",
          provider_code: "SIMULATED",
          direction: "CALL",
          amount: "100.00",
          currency: "USD",
          payout_percentage: "82.00",
          entry_price: "1.10000",
          exit_price: "1.10200",
          expiry_duration: 60,
          entry_timestamp: new Date().toISOString(),
          expiry_timestamp: new Date().toISOString(),
          settlement_timestamp: new Date().toISOString(),
          remaining_seconds: 0,
          profit_loss: "82.00",
          total_return: "182.00",
          status: "SETTLED",
          result: "WIN",
          created_at: new Date().toISOString(),
        },
      ],
      total: 1,
    });
    vi.spyOn(historyService, "getOpenTrades").mockResolvedValue([]);
    vi.spyOn(historyService, "getPerformance").mockResolvedValue({
      total_trades: 1,
      winning_trades: 1,
      losing_trades: 0,
      win_rate: "100.00",
      total_invested: "100.00",
      total_gross_payout: "182.00",
      total_profit: "82.00",
      total_loss: "0.00",
      net_result: "82.00",
      average_trade_amount: "100.00",
      average_payout_rate: "82.00",
      daily_activity: [],
      by_asset_class: [],
      live_vs_otc: [],
    });
    vi.spyOn(historyService, "getDeposits").mockResolvedValue({ items: [], total: 0 });
    vi.spyOn(historyService, "getWithdrawals").mockResolvedValue({ items: [], total: 0 });
    vi.spyOn(historyService, "getWalletTransactions").mockResolvedValue({ items: [], total: 0 });
    vi.spyOn(historyService, "getRewards").mockResolvedValue({ items: [], total: 0 });
    vi.spyOn(historyService, "getActivity").mockResolvedValue({ items: [], total: 0 });
  });

  it("renders summary cards, trade history, performance tab, and export modal", async () => {
    render(
      <MemoryRouter>
        <HistoryPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByText("TRD-WIN-100")).toBeInTheDocument();
    });

    expect(screen.getAllByText("+$82.00").length).toBeGreaterThanOrEqual(1);
    expect(screen.getByText("$250.00")).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: "Performance" }));
    await waitFor(() => {
      expect(screen.getByText("Settled Win Rate")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("button", { name: /Export CSV \/ PDF/i }));
    await waitFor(() => {
      expect(screen.getByText("Download History Report")).toBeInTheDocument();
    });
  });
});
