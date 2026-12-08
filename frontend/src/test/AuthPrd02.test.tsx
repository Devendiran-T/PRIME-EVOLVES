import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PasswordStrengthMeter } from "../components/forms/PasswordStrengthMeter";
import { LoginPage } from "../pages/Auth/LoginPage";
import { RegisterPage } from "../pages/Auth/RegisterPage";
import { VerifyEmailPage } from "../pages/Auth/VerifyEmailPage";
import { authService } from "../services/authService";

function renderWithQuery(ui: React.ReactElement, initialEntries = ["/"]) {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  });
  return render(
    <QueryClientProvider client={client}>
      <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
    </QueryClientProvider>
  );
}

describe("PRD 02 Registration, OTP Verification & Login", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
    localStorage.clear();
    vi.spyOn(authService, "getGoogleOAuthStatus").mockResolvedValue({
      enabled: false,
      message: "Google OAuth disabled",
    });
  });

  it("evaluates password strength rules accurately", () => {
    const { rerender } = render(<PasswordStrengthMeter password="abc" />);
    expect(screen.getByText("Weak")).toBeInTheDocument();

    rerender(<PasswordStrengthMeter password="Abcdef12" />);
    expect(screen.getByText("Medium")).toBeInTheDocument();

    rerender(<PasswordStrengthMeter password="StrongPass!1" />);
    expect(screen.getByText("Strong")).toBeInTheDocument();
  });

  it("syncs country dial code, validates registration, and navigates to OTP verification", async () => {
    const registerSpy = vi.spyOn(authService, "register").mockResolvedValue({
      message: "Registration successful.",
      user_id: 42,
      email: "new@example.com",
      status: "PENDING_VERIFICATION",
      email_verified: false,
      dev_verification_otp: "482913",
      resend_cooldown_seconds: 60,
    });

    renderWithQuery(
      <Routes>
        <Route path="/register" element={<RegisterPage />} />
        <Route path="/verify-email" element={<VerifyEmailPage />} />
      </Routes>,
      ["/register"]
    );

    fireEvent.change(screen.getByLabelText(/Country/i), {
      target: { value: "India" },
    });
    expect(screen.getByLabelText(/^Code$/i)).toHaveValue("+91");

    fireEvent.change(screen.getByLabelText(/Full Name/i), {
      target: { value: "Rohan Sharma" },
    });
    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: "new@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/Phone Number/i), {
      target: { value: "9876543210" },
    });
    fireEvent.change(screen.getByLabelText(/^Password$/i), {
      target: { value: "StrongPass!1" },
    });
    fireEvent.change(screen.getByLabelText(/^Confirm Password$/i), {
      target: { value: "StrongPass!1" },
    });
    fireEvent.click(screen.getByRole("checkbox"));
    fireEvent.click(screen.getByRole("button", { name: /Create Account/i }));

    await waitFor(() => {
      expect(registerSpy).toHaveBeenCalled();
      expect(
        screen.getByRole("heading", { name: /Verify Your Email/i })
      ).toBeInTheDocument();
      expect(screen.getByText("482913")).toBeInTheDocument();
    });
  });

  it("supports 6-digit OTP paste and verification submission", async () => {
    const verifySpy = vi
      .spyOn(authService, "verifyEmail")
      .mockResolvedValue({ message: "Email verified successfully." });

    renderWithQuery(<VerifyEmailPage />, ["/verify-email?email=otp@example.com"]);

    const firstDigit = screen.getByLabelText(/OTP digit 1/i);
    fireEvent.paste(firstDigit, {
      clipboardData: { getData: () => "123456" },
    });

    expect(screen.getByLabelText(/OTP digit 6/i)).toHaveValue("6");
    fireEvent.click(screen.getByRole("button", { name: /Verify Email/i }));

    await waitFor(() => {
      expect(verifySpy).toHaveBeenCalledWith({
        email: "otp@example.com",
        otp: "123456",
      });
      expect(screen.getByText(/Email verified successfully/i)).toBeInTheDocument();
    });
  });

  it("shows OTP verification prompt when login returns unverified email error", async () => {
    vi.spyOn(authService, "login").mockRejectedValue({
      isAxiosError: true,
      response: {
        status: 403,
        data: { message: "Email address is not verified." },
      },
    });

    renderWithQuery(<LoginPage />);

    fireEvent.change(screen.getByLabelText(/Email Address/i), {
      target: { value: "pending@example.com" },
    });
    fireEvent.change(screen.getByLabelText(/^Password$/i), {
      target: { value: "StrongPass!1" },
    });
    fireEvent.click(screen.getByRole("button", { name: /Sign In/i }));

    await waitFor(() => {
      expect(
        screen.getByText(/Email address is not verified/i)
      ).toBeInTheDocument();
    });
    expect(
      screen.getByRole("button", { name: /OAuth Not Configured/i })
    ).toBeDisabled();
  });

  it("auto-fills and stores both email and password via Credential Management API without saving plaintext password in localStorage", async () => {
    const getCredMock = vi.fn().mockResolvedValue({
      id: "auto@example.com",
      password: "SavedPassword!99",
      type: "password",
    });
    const storeCredMock = vi.fn().mockResolvedValue(undefined);
    class MockPasswordCredential {
      id: string;
      password: string;
      name?: string;
      constructor(data: { id: string; password: string; name?: string }) {
        this.id = data.id;
        this.password = data.password;
        this.name = data.name;
      }
    }

    Object.defineProperty(navigator, "credentials", {
      configurable: true,
      value: {
        get: getCredMock,
        store: storeCredMock,
      },
    });
    (
      window as unknown as { PasswordCredential?: typeof MockPasswordCredential }
    ).PasswordCredential = MockPasswordCredential;

    vi.spyOn(authService, "login").mockResolvedValue({
      access_token: "token-123",
      token_type: "bearer",
      expires_in: 1800,
    });
    vi.spyOn(authService, "getMe").mockResolvedValue({
      id: 7,
      email: "auto@example.com",
      full_name: "Auto Trader",
      phone: null,
      country: "India",
      status: "ACTIVE",
      email_verified: true,
      roles: ["USER"],
      last_login_at: null,
      created_at: "2026-12-08T00:00:00Z",
    });

    renderWithQuery(
      <Routes>
        <Route path="/login" element={<LoginPage />} />
        <Route path="/dashboard" element={<div>Dashboard Ready</div>} />
      </Routes>,
      ["/login"]
    );

    const emailInput = screen.getByLabelText(/Email Address/i);
    const passwordInput = screen.getByLabelText(/^Password$/i);

    await waitFor(() => {
      expect(emailInput).toHaveValue("auto@example.com");
      expect(passwordInput).toHaveValue("SavedPassword!99");
    });

    fireEvent.click(screen.getByRole("button", { name: /Sign In/i }));

    await waitFor(() => {
      expect(storeCredMock).toHaveBeenCalledTimes(1);
      expect(screen.getByText("Dashboard Ready")).toBeInTheDocument();
    });

    expect(localStorage.getItem("pe_saved_email")).toBe("auto@example.com");
    expect(JSON.stringify(localStorage)).not.toContain("SavedPassword!99");

    delete (window as unknown as { PasswordCredential?: typeof MockPasswordCredential })
      .PasswordCredential;
  });
});
