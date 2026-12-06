import { useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PublicHeader } from "../../components/layout/PublicHeader";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";

export function VerifyEmailPage() {
  const [params] = useSearchParams();
  const [token, setToken] = useState(params.get("token") ?? "");
  const [resendEmail, setResendEmail] = useState("");
  const [statusMsg, setStatusMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await authService.verifyEmail(token);
      setStatusMsg(res.message);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    } finally {
      setSubmitting(false);
    }
  };

  const handleResend = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      const res = await authService.resendVerification(resendEmail);
      setStatusMsg(res.message);
      if (res.dev_token) {
        setToken(res.dev_token);
      }
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-slate-100">
      <PublicHeader />
      <main className="mx-auto flex max-w-md flex-col justify-center gap-6 px-4 py-16">
        <Card
          title="Verify Email"
          subtitle="Enter your single-use verification token to activate your account."
        >
          <form onSubmit={handleVerify} className="space-y-4">
            {error && <ErrorBanner message={error} />}
            {statusMsg && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
                {statusMsg}{" "}
                <Link to={ROUTES.LOGIN} className="font-semibold underline">
                  Sign in →
                </Link>
              </div>
            )}
            <div>
              <label htmlFor="verify-token" className="block text-xs font-medium text-slate-300">
                Verification Token
              </label>
              <input
                id="verify-token"
                value={token}
                onChange={(e) => setToken(e.target.value)}
                required
                className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 font-mono text-xs text-slate-100"
              />
            </div>
            <button
              type="submit"
              disabled={submitting}
              className="w-full rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
            >
              {submitting ? "Verifying..." : "Verify Email"}
            </button>
          </form>
        </Card>

        <Card title="Resend Verification">
          <form onSubmit={handleResend} className="flex gap-2">
            <input
              type="email"
              placeholder="you@example.com"
              value={resendEmail}
              onChange={(e) => setResendEmail(e.target.value)}
              required
              className="flex-1 rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-xs text-slate-100"
            />
            <button
              type="submit"
              className="rounded-lg border border-borderSubtle px-3 py-2 text-xs font-medium text-slate-200 hover:bg-elevated"
            >
              Resend
            </button>
          </form>
        </Card>
      </main>
    </div>
  );
}
