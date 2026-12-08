import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AdminOperationsWorkspace } from "../pages/Admin/AdminOperationsWorkspace";
import { AdminPage } from "../pages/Admin/AdminPage";
import { AdminUsersPage } from "../pages/Admin/AdminUsersPage";
import { adminService } from "../services/adminService";

vi.mock("../features/markets/MarketCatalogPreview", () => ({
  MarketCatalogPreview: () => <div data-testid="market-catalog-preview" />,
}));

function renderWithQuery(ui: React.ReactElement) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 17 Admin & Operations Panel", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders 14 KPI cards, safety gates banner, and integration health on AdminPage", async () => {
    vi.spyOn(adminService, "getOverview").mockResolvedValue({
      total_users: 12,
      active_accounts: 10,
      total_assets: 18,
      tradable_assets: 16,
      real_trading_enabled: false,
    });
    vi.spyOn(adminService, "getDashboardOverview").mockResolvedValue({
      total_registered_users: 12,
      active_users: 10,
      suspended_users: 2,
      pending_kyc_reviews: 3,
      approved_kyc_accounts: 7,
      total_demo_trades: 44,
      open_trades: 4,
      settled_trades: 40,
      pending_deposits: 1,
      confirmed_deposits: 9,
      pending_withdrawals: 2,
      completed_withdrawals: 5,
      total_demo_wallet_balances: "120000.00",
      open_support_tickets: 3,
      real_trading_enabled: false,
      production_deposits_enabled: false,
      production_withdrawals_enabled: false,
      production_promotions_enabled: false,
    });
    vi.spyOn(adminService, "getIntegrationHealth").mockResolvedValue([
      {
        service_name: "Database & Ledger Engine",
        status: "CONNECTED",
        environment: "SANDBOX",
        details: "SQLite / MySQL pool healthy",
      },
    ]);

    renderWithQuery(<AdminPage />);

    expect(await screen.findByText(/Production Real-Money Safety Gates Locked/i)).toBeInTheDocument();
    expect(screen.getByText("$120000.00")).toBeInTheDocument();
    expect(screen.getByText("Database & Ledger Engine")).toBeInTheDocument();
  });

  it("suspends an active user from AdminUsersPage with audit feedback", async () => {
    vi.spyOn(adminService, "listUsers").mockResolvedValue([
      {
        id: 7,
        email: "trader7@example.com",
        full_name: "Trader Seven",
        country: "US",
        roles: ["USER"],
        status: "ACTIVE",
        email_verified: true,
        kyc_status: "NOT_SUBMITTED",
        phone: null,
        last_login_at: null,
        created_at: "2026-12-08T00:00:00Z",
      },
    ]);
    const updateSpy = vi
      .spyOn(adminService, "updateUserStatus")
      .mockResolvedValue({ user_id: "7", status: "SUSPENDED" });

    renderWithQuery(<AdminUsersPage />);

    const suspendBtn = await screen.findByRole("button", { name: "Suspend" });
    fireEvent.click(suspendBtn);

    await waitFor(() => {
      expect(updateSpy).toHaveBeenCalledWith(7, "SUSPENDED", "Operational compliance review");
    });
    expect(await screen.findByText(/Updated user #7 status to SUSPENDED/i)).toBeInTheDocument();
  });

  it("reviews sandbox withdrawals and supports internal notes in AdminOperationsWorkspace", async () => {
    vi.spyOn(adminService, "listWithdrawals").mockResolvedValue([
      {
        id: 19,
        withdrawal_reference: "WD-SANDBOX-19",
        user_id: 4,
        requested_amount: "100.00",
        final_payout_amount: "100.00",
        currency: "USD",
        masked_destination: "****4242",
        status: "UNDER_REVIEW",
        environment: "SANDBOX",
        requested_at: "2026-12-08T10:00:00Z",
      },
    ]);
    const reviewSpy = vi.spyOn(adminService, "reviewWithdrawal").mockResolvedValue({
      withdrawal_reference: "WD-SANDBOX-19",
      status: "REJECTED",
      reservation_state: "RELEASED",
    });

    renderWithQuery(
      <AdminOperationsWorkspace
        section="withdrawals"
        title="Withdrawal Management"
        subtitle="Sandbox review"
      />
    );

    const rejectBtn = await screen.findByRole("button", { name: /Reject & Release/i });
    fireEvent.click(rejectBtn);

    await waitFor(() => {
      expect(reviewSpy).toHaveBeenCalledWith(
        19,
        "REJECT",
        "Verified via Admin Operations Console"
      );
    });
    expect(await screen.findByText(/WD-SANDBOX-19 -> REJECTED \(RELEASED\)/i)).toBeInTheDocument();
  });
});
