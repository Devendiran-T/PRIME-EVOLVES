import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PublicHeader } from "../../components/layout/PublicHeader";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";

const schema = z.object({
  email: z.string().email("Enter a valid email address"),
});

export function ForgotPasswordPage() {
  const [message, setMessage] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<{ email: string }>({ resolver: zodResolver(schema) });

  const onSubmit = async (values: { email: string }) => {
    setError(null);
    try {
      const res = await authService.forgotPassword(values.email);
      setMessage(res.message);
      setDevToken(res.dev_token ?? null);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-slate-100">
      <PublicHeader />
      <main className="mx-auto flex max-w-md flex-col justify-center px-4 py-16">
        <Card
          title="Forgot Password"
          subtitle="Request a single-use password reset token."
        >
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {error && <ErrorBanner message={error} />}
            {message && (
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-xs text-emerald-200">
                {message}
              </div>
            )}
            {devToken && (
              <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                <p>Development Reset Token:</p>
                <code className="mt-1 block break-all font-mono">{devToken}</code>
                <Link
                  to={`${ROUTES.RESET_PASSWORD}?token=${encodeURIComponent(devToken)}`}
                  className="mt-2 inline-block font-semibold text-accent hover:underline"
                >
                  Reset Password Now →
                </Link>
              </div>
            )}
            <div>
              <label htmlFor="email" className="block text-xs font-medium text-slate-300">
                Email Address
              </label>
              <input
                id="email"
                type="email"
                {...register("email")}
                className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
              />
              {errors.email && (
                <p className="mt-1 text-xs text-rose-400">{errors.email.message}</p>
              )}
            </div>
            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
            >
              {isSubmitting ? "Sending..." : "Request Password Reset"}
            </button>
          </form>
        </Card>
      </main>
    </div>
  );
}
