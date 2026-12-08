import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useSearchParams } from "react-router-dom";
import { z } from "zod";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { PasswordStrengthMeter } from "../../components/forms/PasswordStrengthMeter";
import { AuthLayout } from "../../components/layout/AuthLayout";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";

const schema = z
  .object({
    token: z.string().min(16, "Reset token is required"),
    new_password: z
      .string()
      .min(8, "Password must be at least 8 characters")
      .regex(/[A-Z]/, "Must contain an uppercase letter")
      .regex(/[a-z]/, "Must contain a lowercase letter")
      .regex(/\d/, "Must contain a number")
      .regex(/[^A-Za-z0-9]/, "Must contain a special character"),
    confirm_password: z.string(),
  })
  .refine((d) => d.new_password === d.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

export function ResetPasswordPage() {
  const [params] = useSearchParams();
  const [showPassword, setShowPassword] = useState(false);
  const [success, setSuccess] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<z.infer<typeof schema>>({
    resolver: zodResolver(schema),
    mode: "onChange",
    defaultValues: { token: params.get("token") ?? "" },
  });

  const newPasswordValue = watch("new_password") ?? "";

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
    <AuthLayout
      title="Reset Password"
      subtitle="Set a strong new password; all existing sessions will be revoked."
      headline="Restore Account Access Safely."
      description="Resetting your password immediately invalidates all other active sessions across devices."
    >
      {success ? (
        <div className="space-y-4 text-sm">
          <div className="rounded-lg border border-[#20C997]/30 bg-[#20C997]/10 p-3 text-xs text-[#20C997]">
            {success}
          </div>
          <Link
            to={ROUTES.LOGIN}
            className="pe-gold-button block w-full rounded-lg px-4 py-2.5 text-center text-sm font-semibold"
          >
            Sign In
          </Link>
        </div>
      ) : (
        <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
          {error && <ErrorBanner message={error} />}
          <div>
            <label htmlFor="token" className="block text-xs font-medium text-zinc-300">
              Reset Token
            </label>
            <input
              id="token"
              type="text"
              {...register("token")}
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-xs text-white focus:border-gold/50 focus:outline-none"
            />
            {errors.token && (
              <p className="mt-1 text-xs text-[#F05D5E]">{errors.token.message}</p>
            )}
          </div>
          <div>
            <label htmlFor="new_password" className="block text-xs font-medium text-zinc-300">
              New Password
            </label>
            <div className="relative mt-1">
              <input
                id="new_password"
                type={showPassword ? "text" : "password"}
                autoComplete="new-password"
                {...register("new_password")}
                className="w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 pr-10 text-sm text-white focus:border-gold/50 focus:outline-none"
              />
              <button
                type="button"
                aria-label={showPassword ? "Hide password" : "Show password"}
                onClick={() => setShowPassword((v) => !v)}
                className="absolute inset-y-0 right-2.5 flex items-center text-textSecondary hover:text-white"
              >
                {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
              </button>
            </div>
            {errors.new_password && (
              <p className="mt-1 text-xs text-[#F05D5E]">{errors.new_password.message}</p>
            )}
            <PasswordStrengthMeter password={newPasswordValue} />
          </div>
          <div>
            <label
              htmlFor="confirm_password"
              className="block text-xs font-medium text-zinc-300"
            >
              Confirm New Password
            </label>
            <input
              id="confirm_password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
              {...register("confirm_password")}
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
            />
            {errors.confirm_password && (
              <p className="mt-1 text-xs text-[#F05D5E]">
                {errors.confirm_password.message}
              </p>
            )}
          </div>
          <PrimaryButton
            type="submit"
            loading={isSubmitting}
            className="w-full py-2.5 text-sm"
          >
            {isSubmitting ? "Updating..." : "Reset Password"}
          </PrimaryButton>
        </form>
      )}
    </AuthLayout>
  );
}
