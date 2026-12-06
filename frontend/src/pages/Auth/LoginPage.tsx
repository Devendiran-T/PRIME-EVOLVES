import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate } from "react-router-dom";
import { z } from "zod";
import { Card } from "../../components/common/Card";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PublicHeader } from "../../components/layout/PublicHeader";
import { ROUTES } from "../../constants/routes";
import { accountService } from "../../services/accountService";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/useAuthStore";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
  remember_me: z.boolean().default(false),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const navigate = useNavigate();
  const { setAccessToken, setUser, setActiveAccount, setInitializing } =
    useAuthStore();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: { remember_me: false },
  });

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    try {
      const tokenResp = await authService.login(values);
      setAccessToken(tokenResp.access_token);
      const user = await authService.getMe();
      setUser(user);
      try {
        const account = await accountService.getActiveAccount();
        setActiveAccount(account);
      } catch {
        setActiveAccount(null);
      }
      setInitializing(false);
      navigate(ROUTES.DASHBOARD, { replace: true });
    } catch (err) {
      setServerError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-slate-100">
      <PublicHeader />
      <main className="mx-auto flex max-w-md flex-col justify-center px-4 py-16">
        <Card title="Sign In" subtitle="Access your trading workspace securely.">
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
            {serverError && (
              <ErrorBanner title="Sign in failed" message={serverError} />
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

            <div>
              <label htmlFor="password" className="block text-xs font-medium text-slate-300">
                Password
              </label>
              <div className="relative mt-1">
                <input
                  id="password"
                  type={showPassword ? "text" : "password"}
                  {...register("password")}
                  className="w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 pr-10 text-sm text-slate-100"
                />
                <button
                  type="button"
                  aria-label={showPassword ? "Hide password" : "Show password"}
                  onClick={() => setShowPassword((v) => !v)}
                  className="absolute inset-y-0 right-2.5 flex items-center text-slate-400 hover:text-slate-200"
                >
                  {showPassword ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
                </button>
              </div>
              {errors.password && (
                <p className="mt-1 text-xs text-rose-400">{errors.password.message}</p>
              )}
            </div>

            <div className="flex items-center justify-between text-xs">
              <label className="flex items-center gap-2 text-slate-300">
                <input
                  type="checkbox"
                  {...register("remember_me")}
                  className="rounded border-borderSubtle bg-canvas"
                />
                <span>Remember me</span>
              </label>
              <Link
                to={ROUTES.FORGOT_PASSWORD}
                className="text-accent hover:underline"
              >
                Forgot password?
              </Link>
            </div>

            <button
              type="submit"
              disabled={isSubmitting}
              className="w-full rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
            >
              {isSubmitting ? "Signing in..." : "Sign In"}
            </button>

            <Link
              to={ROUTES.TERMINAL}
              className="block w-full rounded-lg border border-gold/40 bg-gold/10 px-4 py-2 text-center text-sm font-semibold text-champagne transition hover:bg-gold/20"
            >
              Skip Sign In — Open Trading Terminal (Dev Mode)
            </Link>
          </form>

          <p className="mt-4 text-center text-xs text-slate-400">
            Need an account?{" "}
            <Link to={ROUTES.REGISTER} className="text-accent hover:underline">
              Create demo account
            </Link>
          </p>
        </Card>
      </main>
    </div>
  );
}
