import { CheckCircle2, Mail, RefreshCw } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useLocation, useNavigate, useSearchParams } from "react-router-dom";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { SecondaryButton } from "../../components/common/SecondaryButton";
import { OtpCodeInput } from "../../components/forms/OtpCodeInput";
import { AuthLayout } from "../../components/layout/AuthLayout";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";

interface VerifyLocationState {
  email?: string;
  devOtp?: string | null;
  devToken?: string | null;
  cooldownSeconds?: number;
}

export function VerifyEmailPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const [params] = useSearchParams();
  const state = (location.state as VerifyLocationState | null) ?? {};

  const initialEmail = state.email ?? params.get("email") ?? "";
  const initialToken = params.get("token") ?? state.devToken ?? "";

  const [email, setEmail] = useState(initialEmail);
  const [editingEmail, setEditingEmail] = useState(!initialEmail && !initialToken);
  const [otp, setOtp] = useState("");
  const [token, setToken] = useState(initialToken);
  const [devOtp, setDevOtp] = useState<string | null>(state.devOtp ?? null);
  const [cooldown, setCooldown] = useState<number>(
    state.email ? state.cooldownSeconds ?? 60 : 0
  );
  const [verified, setVerified] = useState(false);
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const [resending, setResending] = useState(false);

  useEffect(() => {
    if (cooldown <= 0) return;
    const timer = window.setInterval(() => {
      setCooldown((prev) => (prev <= 1 ? 0 : prev - 1));
    }, 1000);
    return () => window.clearInterval(timer);
  }, [cooldown]);

  const handleVerifyOtp = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (!email.trim()) {
      setError("Enter your email address to verify your 6-digit code.");
      return;
    }
    if (!/^\d{6}$/.test(otp)) {
      setError("Enter the complete 6-digit verification code.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await authService.verifyEmail({ email: email.trim(), otp });
      setVerified(true);
      setStatusMsg(res.message);
      localStorage.setItem("pe_saved_email", email.trim());
      setTimeout(() => {
        navigate(ROUTES.LOGIN, { replace: true });
      }, 1500);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleVerifyToken = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await authService.verifyEmail(token);
      setVerified(true);
      setStatusMsg(res.message);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleResend = async () => {
    if (!email.trim()) {
      setError("Enter your email address before requesting a new code.");
      setEditingEmail(true);
      return;
    }
    setError(null);
    setResending(true);
    try {
      const res = await authService.resendVerification(email.trim());
      setStatusMsg(res.message);
      setCooldown(res.cooldown_seconds ?? 60);
      if (res.dev_otp) setDevOtp(res.dev_otp);
      if (res.dev_token) setToken(res.dev_token);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setResending(false);
    }
  };

  return (
    <AuthLayout
      title="Verify Your Email"
      subtitle="Enter the 6-digit one-time verification code sent to your inbox."
      headline="Single-Use OTP Account Protection."
      description="Verify your email ownership before accessing your trading workspace. Codes expire automatically and cannot be reused."
      footer={
        <p className="text-center text-xs text-textSecondary">
          Already verified?{" "}
          <Link to={ROUTES.LOGIN} className="font-semibold text-champagne hover:underline">
            Sign in
          </Link>
        </p>
      }
    >
      <div className="space-y-5">
        {error && <ErrorBanner title="Verification error" message={error} />}

        {verified ? (
          <div className="space-y-4 rounded-xl border border-[#20C997]/35 bg-[#20C997]/10 p-4 text-xs text-[#20C997]">
            <div className="flex items-center gap-2 font-semibold">
              <CheckCircle2 className="h-4 w-4" />
              <span>{statusMsg ?? "Email verified successfully."}</span>
            </div>
            <Link
              to={ROUTES.LOGIN}
              className="inline-block font-semibold text-white underline"
            >
              Continue to Sign In →
            </Link>
          </div>
        ) : (
          <>
            {statusMsg && (
              <div className="rounded-xl border border-gold/30 bg-gold/10 p-3 text-xs text-champagne">
                {statusMsg}
              </div>
            )}

            {devOtp && (
              <div className="rounded-xl border border-amber-500/35 bg-amber-500/10 p-3 text-xs text-amber-200">
                <p className="font-semibold">Development Verification OTP:</p>
                <p className="mt-1 font-mono text-base font-bold tracking-[0.25em] text-white">
                  {devOtp}
                </p>
              </div>
            )}

            <div className="flex items-center justify-between rounded-xl border border-borderSubtle bg-obsidianPanel px-3.5 py-2.5 text-xs">
              <div className="flex items-center gap-2 min-w-0">
                <Mail className="h-4 w-4 shrink-0 text-gold" />
                {editingEmail ? (
                  <input
                    type="email"
                    aria-label="Verification email address"
                    placeholder="you@example.com"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    className="w-full rounded border border-borderSubtle bg-obsidian px-2 py-1 text-xs text-white focus:border-gold/50 focus:outline-none"
                  />
                ) : (
                  <span className="truncate font-mono text-white">{email}</span>
                )}
              </div>
              <button
                type="button"
                onClick={() => setEditingEmail((v) => !v)}
                className="ml-3 shrink-0 text-[11px] font-semibold text-champagne hover:underline"
              >
                {editingEmail ? "Done" : "Change email"}
              </button>
            </div>

            <form onSubmit={handleVerifyOtp} className="space-y-4">
              <div>
                <label className="mb-2 block text-xs font-medium text-zinc-300">
                  6-Digit Verification Code
                </label>
                <OtpCodeInput
                  value={otp}
                  onChange={setOtp}
                  disabled={submitting}
                />
              </div>

              <PrimaryButton
                type="submit"
                loading={submitting}
                className="w-full py-2.5 text-sm"
              >
                {submitting ? "Verifying..." : "Verify Email"}
              </PrimaryButton>
            </form>

            <div className="flex items-center justify-between border-t border-borderSubtle pt-4 text-xs">
              <span className="text-textSecondary">
                {cooldown > 0
                  ? `Resend available in ${cooldown}s`
                  : "Didn't receive the code?"}
              </span>
              <SecondaryButton
                onClick={handleResend}
                disabled={cooldown > 0 || resending}
                loading={resending}
                icon={<RefreshCw className="h-3.5 w-3.5" />}
              >
                Resend OTP
              </SecondaryButton>
            </div>

            {params.get("token") && (
              <form
                onSubmit={handleVerifyToken}
                className="space-y-3 border-t border-borderSubtle pt-4"
              >
                <label
                  htmlFor="verify-token"
                  className="block text-xs font-medium text-textSecondary"
                >
                  Or verify using link token
                </label>
                <input
                  id="verify-token"
                  value={token}
                  onChange={(e) => setToken(e.target.value)}
                  className="w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-xs text-white"
                />
                <SecondaryButton type="submit" loading={submitting} className="w-full">
                  Verify With Token
                </SecondaryButton>
              </form>
            )}
          </>
        )}
      </div>
    </AuthLayout>
  );
}
