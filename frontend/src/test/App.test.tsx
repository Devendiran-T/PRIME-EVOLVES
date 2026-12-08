import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AccountModeSelector } from "../components/accounts/AccountModeSelector";
import { ProtectedRoute } from "../components/auth/ProtectedRoute";
import { ErrorBanner } from "../components/common/ErrorBanner";
import { AppShell } from "../components/layout/AppShell";
import { ForgotPasswordPage } from "../pages/Auth/ForgotPasswordPage";
import { LoginPage } from "../pages/Auth/LoginPage";
import { RegisterPage } from "../pages/Auth/RegisterPage";
import { DashboardPage } from "../pages/Dashboard/DashboardPage";
import { LandingPage } from "../pages/Landing/LandingPage";
import { ProfilePage } from "../pages/Profile/ProfilePage";
import { apiClient, extractApiErrorMessage } from "../services/apiClient";
import { authService } from "../services/authService";
import { userService } from "../services/userService";
import { useAuthStore } from "../stores/useAuthStore";

vi.mock("../services/healthService", () => ({
  healthService: {
    getSystemHealth: vi.fn().mockResolvedValue({
      status: "healthy",
      service: "Veltrix Markets",
      environment: "test",
      timestamp: "2026-12-06T00:00:00Z",
      real_trading_enabled: false,
      components: [
        { name: "mysql", status: "healthy", detail: "connected" },
        { name: "redis", status: "healthy", detail: "connected" },
      ],
    }),
  },
}));

vi.mock("../services/providerService", () => ({
  providerService: {
    listStatuses: vi.fn().mockResolvedValue([]),
  },
}));

vi.mock("../services/accountService", () => ({
  accountService: {
    listAccountTypes: vi.fn().mockResolvedValue([]),
    listAccounts: vi.fn().mockResolvedValue([]),
    getActiveAccount: vi.fn().mockResolvedValue({
      id: 1,
      user_id: 1,
      account_number: "DEMO-1-ABCD",
      account_type: "DEMO",
      currency: "USD",
      balance: "10000.00000000",
      status: "ACTIVE",
      is_active: true,
      is_default: true,
      real_trading_enabled: false,
      created_at: "2026-12-06T00:00:00Z",
    }),
    switchAccountMode: vi.fn().mockResolvedValue({
      id: 1,
      user_id: 1,
      account_number: "DEMO-1-ABCD",
      account_type: "DEMO",
      currency: "USD",
      balance: "10000.00000000",
      status: "ACTIVE",
      is_active: true,
      is_default: true,
      real_trading_enabled: false,
      created_at: "2026-12-06T00:00:00Z",
    }),
  },
}));

vi.mock("../services/marketService", () => ({
  marketService: {
    listCategories: vi.fn().mockResolvedValue([]),
    listAssets: vi.fn().mockResolvedValue({ items: [], total: 0 }),
  },
}));

describe("Platform & Auth Frontend", () => {
  beforeEach(() => {
    useAuthStore.setState({
      accessToken: "test-access-token",
      isInitializing: false,
      user: {
        id: 1,
        email: "trader@example.com",
        full_name: "Alex Morgan",
        phone: null,
        country: "United Kingdom",
        status: "ACTIVE",
        email_verified: true,
        roles: ["USER"],
        last_login_at: null,
        created_at: "2026-12-06T00:00:00Z",
      },
      activeAccount: {
        id: 1,
        user_id: 1,
        account_number: "DEMO-1-ABCD",
        account_type: "DEMO",
        currency: "USD",
        balance: "10000.00000000",
        status: "ACTIVE",
        is_active: true,
        is_default: true,
        real_trading_enabled: false,
        created_at: "2026-12-06T00:00:00Z",
      },
    });
  });

  it("renders the landing page with brand title", () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <LandingPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(screen.getAllByText(/PRIME/i).length).toBeGreaterThan(0);
    expect(screen.getAllByText(/EVOLVES/i).length).toBeGreaterThan(0);
    expect(
      screen.getAllByText(/Smarter Trading\. Greater Opportunities\./i).length
    ).toBeGreaterThan(0);
  });

  it("renders authenticated AppShell layout and DashboardPage", async () => {
    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter initialEntries={["/app/dashboard"]}>
          <Routes>
            <Route element={<AppShell />}>
              <Route path="/app/dashboard" element={<DashboardPage />} />
            </Route>
          </Routes>
        </MemoryRouter>
      </QueryClientProvider>
    );

    expect(screen.getByText(/Welcome back, Alex/i)).toBeInTheDocument();
    expect(screen.getAllByText(/DEMO-1-ABCD/i).length).toBeGreaterThan(0);
  });

  it("redirects unauthenticated users via ProtectedRoute", () => {
    useAuthStore.getState().clearAuth();
    render(
      <MemoryRouter initialEntries={["/app/dashboard"]}>
        <Routes>
          <Route
            path="/app/dashboard"
            element={
              <ProtectedRoute>
                <div>Secret Dashboard</div>
              </ProtectedRoute>
            }
          />
          <Route path="/login" element={<div>Login Screen</div>} />
        </Routes>
      </MemoryRouter>
    );
    expect(screen.getByText(/Login Screen/i)).toBeInTheDocument();
  });

  it("renders AccountModeSelector with REAL locked", () => {
    render(<AccountModeSelector />);
    expect(screen.getByRole("button", { name: /DEMO/i })).toBeEnabled();
    expect(screen.getByRole("button", { name: /REAL \(Locked\)/i })).toBeDisabled();
  });

  it("renders RegisterPage, LoginPage, and ForgotPasswordPage with credential autofill attributes", async () => {
    localStorage.setItem("pe_saved_email", "saved@example.com");
    const forgotSpy = vi
      .spyOn(authService, "forgotPassword")
      .mockResolvedValue({ message: "Reset instructions issued." });
    vi.spyOn(authService, "getGoogleOAuthStatus").mockResolvedValue({
      enabled: false,
      message: "OAuth not configured",
    });

    const queryClient = new QueryClient({
      defaultOptions: { queries: { retry: false } },
    });

    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <RegisterPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(screen.getAllByText(/Create Account/i).length).toBeGreaterThan(0);

    cleanup();
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <LoginPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    expect(screen.getAllByText(/Sign In/i).length).toBeGreaterThan(0);

    const loginEmail = screen.getByLabelText(/Email Address/i);
    expect(loginEmail).toHaveAttribute("autocomplete", "username");
    expect(loginEmail).toHaveValue("saved@example.com");
    expect(screen.getByLabelText(/^Password$/i)).toHaveAttribute(
      "autocomplete",
      "current-password"
    );
    localStorage.removeItem("pe_saved_email");

    cleanup();
    render(
      <QueryClientProvider client={queryClient}>
        <MemoryRouter>
          <ForgotPasswordPage />
        </MemoryRouter>
      </QueryClientProvider>
    );
    const forgotBtn = screen.getByRole("button", { name: /Request Password Reset/i });
    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: "trader@example.com" },
    });
    fireEvent.click(forgotBtn);

    await waitFor(() => {
      expect(forgotSpy).toHaveBeenCalledWith("trader@example.com");
    });
  });

  it("loads and updates ProfilePage", async () => {
    vi.spyOn(userService, "getMe").mockResolvedValue(useAuthStore.getState().user!);
    vi.spyOn(userService, "getProfile").mockResolvedValue({
      user_id: 1,
      first_name: "Alex",
      last_name: "Morgan",
      display_name: "AlexM",
      country_code: "GB",
      preferred_language: "en",
      timezone: "UTC",
      avatar_url: null,
    });
    const updateMeSpy = vi.spyOn(userService, "updateMe").mockResolvedValue({
      ...useAuthStore.getState().user!,
      full_name: "Alex J. Morgan",
    });
    vi.spyOn(userService, "updateProfile").mockResolvedValue({
      user_id: 1,
      first_name: "Alex",
      last_name: "Morgan",
      display_name: "AlexM",
      country_code: "GB",
      preferred_language: "en",
      timezone: "UTC",
      avatar_url: null,
    });

    render(
      <MemoryRouter>
        <ProfilePage />
      </MemoryRouter>
    );

    const nameInput = await screen.findByLabelText(/Full Name/i);
    fireEvent.change(nameInput, { target: { value: "Alex J. Morgan" } });
    fireEvent.click(screen.getByRole("button", { name: /Save Profile/i }));

    await waitFor(() => {
      expect(updateMeSpy).toHaveBeenCalled();
    });
  });

  it("renders ErrorBanner and initializes apiClient", () => {
    render(<ErrorBanner title="Connection Error" message="Backend unreachable" />);
    expect(screen.getByRole("alert")).toHaveTextContent("Backend unreachable");
    expect(apiClient.defaults.baseURL).toContain("/api/v1");
    expect(extractApiErrorMessage(new Error("Boom"))).toBe("Boom");
  });
});
