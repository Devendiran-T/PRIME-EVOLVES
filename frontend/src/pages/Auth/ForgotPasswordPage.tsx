import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link } from "react-router-dom";
import { z } from "zod";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { AuthLayout } from "../../components/layout/AuthLayout";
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
    <AuthLayout
      title="Forgot Password"
      subtitle="Request a single-use password recovery token."
      headline="Secure Account Recovery."
      description="Recovery tokens are cryptographically generated, single-use, time-limited, and never reveal whether an email is registered."
      footer={
        <p className="text-center text-xs text-textSecondary">
          Remembered your password?{" "}
          <Link to={ROUTES.LOGIN} className="font-semibold text-champagne hover:underline">
            Back to Sign In
          </Link>
        </p>
      }
    >
      <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
        {error && <ErrorBanner message={error} />}
        {message && (
          <div className="rounded-lg border border-[#20C997]/30 bg-[#20C997]/10 p-3 text-xs text-[#20C997]">
            {message}
          </div>
        )}
        {devToken && (
          <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
            <p>Development Reset Token:</p>
            <code className="mt-1 block break-all font-mono">{devToken}</code>
            <Link
              to={`${ROUTES.RESET_PASSWORD}?token=${encodeURIComponent(devToken)}`}
              className="mt-2 inline-block font-semibold text-champagne hover:underline"
            >
              Reset Password Now →
            </Link>
          </div>
        )}
        <div>
          <label htmlFor="email" className="block text-xs font-medium text-zinc-300">
            Email Address
          </label>
          <input
            id="email"
            type="email"
            autoComplete="email"
            {...register("email")}
            className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
          />
          {errors.email && (
            <p className="mt-1 text-xs text-[#F05D5E]">{errors.email.message}</p>
          )}
        </div>
        <PrimaryButton
          type="submit"
          loading={isSubmitting}
          className="w-full py-2.5 text-sm"
        >
          {isSubmitting ? "Sending..." : "Request Password Reset"}
        </PrimaryButton>
      </form>
    </AuthLayout>
  );
}
