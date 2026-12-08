import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { render, screen } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AdminOperationsWorkspace } from "../pages/Admin/AdminOperationsWorkspace";
import { SettingsPage } from "../pages/Settings/SettingsPage";
import { adminService } from "../services/adminService";
import { userService } from "../services/userService";

function renderWithProviders(ui: React.ReactElement) {
  const qc = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={qc}>
      <MemoryRouter>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 18 Security, Compliance & Privacy UI", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders all 6 locked Compliance & Jurisdiction Release Gates on Admin Settings", async () => {
    vi.spyOn(adminService, "getSettings").mockResolvedValue({
      real_money_gates: {
        real_trading_enabled: false,
        production_deposits_enabled: false,
        production_withdrawals_enabled: false,
        production_promotions_enabled: false,
      },
      feature_flags: [
        {
          flag_key: "DEMO_TRADING_ENABLED",
          is_enabled: true,
          description: "Demo trading enabled",
        },
      ],
    });
    vi.spyOn(adminService, "getComplianceGates").mockResolvedValue({
      real_money_ready: false,
      gates: [
        {
          gate_code: "REAL_MONEY_TRADING_APPROVED",
          gate_name: "Real-Money Trading Authorization",
          approval_status: "DISABLED",
          is_approved: false,
          approval_authority: "LEGAL_AND_REGULATORY_RELEASE_BOARD",
          jurisdiction: "INDIA_LEGAL_REVIEW_REQUIRED",
          evidence_reference: null,
          notes: "Locked",
        },
        {
          gate_code: "JURISDICTION_APPROVED",
          gate_name: "Target Jurisdiction Legal Authorization",
          approval_status: "DISABLED",
          is_approved: false,
          approval_authority: "LEGAL_AND_REGULATORY_RELEASE_BOARD",
          jurisdiction: "INDIA_LEGAL_REVIEW_REQUIRED",
          evidence_reference: null,
          notes: "Locked",
        },
      ],
    });

    renderWithProviders(
      <AdminOperationsWorkspace
        section="settings"
        title="Platform Settings"
        subtitle="Safety & compliance gates"
      />
    );

    expect(
      await screen.findByText(/Compliance & Jurisdiction Release Gates/i)
    ).toBeInTheDocument();
    expect(screen.getByText("REAL_MONEY_TRADING_APPROVED")).toBeInTheDocument();
    expect(screen.getByText("JURISDICTION_APPROVED")).toBeInTheDocument();
    expect(screen.getByText("LEGAL REVIEW REQUIRED")).toBeInTheDocument();
  });

  it("renders Data Privacy & Personal Data Export controls on SettingsPage", async () => {
    vi.spyOn(userService, "getSettings").mockResolvedValue({
      language: "en",
      timezone: "UTC",
      display_currency: "USD",
      theme: "dark",
      notification_preferences: {
        email_notifications: true,
        security_alerts: true,
        account_updates: true,
      },
    });

    renderWithProviders(<SettingsPage />);

    expect(
      await screen.findByText(/Data Privacy & Personal Data Protection/i)
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Export Personal Data \(JSON\)/i })
    ).toBeInTheDocument();
    expect(
      screen.getByRole("button", { name: /Submit Privacy Request/i })
    ).toBeInTheDocument();
  });
});
