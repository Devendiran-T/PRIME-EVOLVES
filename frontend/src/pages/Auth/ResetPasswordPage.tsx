import { zodResolver } from "@hookform/resolvers/zod";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useSearchParams } from "react-router-dom";
import { z } from "zod";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PublicHeader } from "../../components/layout/PublicHeader";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";

const schema = z
  .object({
    token: z.string().min(16, "Reset token is required"),
    new_password: z.string().min(10, "Password must be at least 10 characters"),
    confirm_password: z.string(),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    defaultValues: { token: params.get("token") ?? "" },
  });

  const onSubmit = async (values: z.infer<typeof schema>) => {
    setError(null);
    try {
      const res = await authService.resetPassword(values);
      setSuccess(res.message);
    } catch (err) {
      setError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-slate-100">
      <PublicHeader />
      <main className="mx-auto flex max-w-md flex-col justify-center px-4 py-16">
        <Card title="Reset Password" subtitle="Set a new password for your account.">
          {success ? (
            <div className="space-y-4 text-sm">
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3 text-emerald-200">
                {success}
              </div>
              <Link
                to={ROUTES.LOGIN}
                className="block w-full rounded-lg bg-accent px-4 py-2 text-center font-semibold text-slate-950"
              >
                Sign In
              </Link>
            </div>
          ) : (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              {error && <ErrorBanner message={error} />}
              <div>
                <label htmlFor="token" className="block text-xs font-medium text-slate-300">
                  Reset Token
                </label>
                <input
                  id="token"
                  type="text"
                  {...register("token")}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 font-mono text-xs text-slate-100"
                />
                {errors.token && (
                  <p className="mt-1 text-xs text-rose-400">{errors.token.message}</p>
                )}
              </div>
              <div>
                <label htmlFor="new_password" className="block text-xs font-medium text-slate-300">
                  New Password
                </label>
                <input
                  id="new_password"
                  type="password"
                  {...register("new_password")}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
                {errors.new_password && (
                  <p className="mt-1 text-xs text-rose-400">{errors.new_password.message}</p>
                )}
              </div>
              <div>
                <label htmlFor="confirm_password" className="block text-xs font-medium text-slate-300">
                  Confirm New Password
                </label>
                <input
                  id="confirm_password"
                  type="password"
                  {...register("confirm_password")}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
                {errors.confirm_password && (
                  <p className="mt-1 text-xs text-rose-400">{errors.confirm_password.message}</p>
                )}
              </div>
              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
              >
                {isSubmitting ? "Updating..." : "Reset Password"}
              </button>
            </form>
          )}
        </Card>
      </main>
    </div>
  );
}
