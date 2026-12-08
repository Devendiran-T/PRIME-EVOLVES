import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import axios from "axios";
import { Eye, EyeOff, Lock } from "lucide-react";
import { useEffect, useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useLocation, useNavigate } from "react-router-dom";
import { z } from "zod";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { AuthLayout } from "../../components/layout/AuthLayout";
import { ROUTES } from "../../constants/routes";
import { accountService } from "../../services/accountService";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";
import { useAuthStore } from "../../stores/useAuthStore";

const SAVED_EMAIL_KEY = "pe_saved_email";

const loginSchema = z.object({
  email: z.string().email("Enter a valid email address"),
  password: z.string().min(1, "Password is required"),
  remember_me: z.boolean().default(false),
});

type LoginFormValues = z.infer<typeof loginSchema>;

export function LoginPage() {
  const navigate = useNavigate();
  const location = useLocation();
  const { setAccessToken, setUser, setActiveAccount, setInitializing } =
    useAuthStore();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [unverifiedEmail, setUnverifiedEmail] = useState<string | null>(null);

  const googleQuery = useQuery({
    queryKey: ["google-oauth-status"],
    queryFn: () => authService.getGoogleOAuthStatus(),
    retry: false,
  });

  const savedEmail =
    typeof window !== "undefined" ? localStorage.getItem(SAVED_EMAIL_KEY) ?? "" : "";

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors, isSubmitting },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginSchema),
    defaultValues: {
      email: savedEmail,
      password: "",
      remember_me: true,
    },
  });

  useEffect(() => {
    if (typeof window === "undefined" || !navigator.credentials?.get) {
      return;
    }
    let cancelled = false;
    navigator.credentials
      .get({
        password: true,
        mediation: "optional",
      } as CredentialRequestOptions)
      .then((cred) => {
        if (cancelled || !cred) {
          return;
        }
        const pwdCred = cred as Credential & { id?: string; password?: string };
        if (pwdCred.id) {
          setValue("email", pwdCred.id, { shouldDirty: true });
        }
        if (pwdCred.password) {
          setValue("password", pwdCred.password, { shouldDirty: true });
          setValue("remember_me", true);
        }
      })
      .catch(() => {
        // Ignore if Credential Management API is unavailable or dismissed
      });
    return () => {
      cancelled = true;
    };
  }, [setValue]);

  const onSubmit = async (values: LoginFormValues) => {
    setServerError(null);
    setUnverifiedEmail(null);
    try {
      const tokenResp = await authService.login(values);
      setAccessToken(tokenResp.access_token);
      const user = await authService.getMe();
      setUser(user);

      if (typeof window !== "undefined") {
        if (values.remember_me) {
          localStorage.setItem(SAVED_EMAIL_KEY, values.email);
          try {
            const CredCtor = (
              window as unknown as {
                PasswordCredential?: new (data: {
                  id: string;
                  password: string;
                  name?: string;
                }) => Credential;
              }
            ).PasswordCredential;
            if (CredCtor && navigator.credentials?.store) {
              await navigator.credentials.store(
                new CredCtor({
                  id: values.email,
                  password: values.password,
                  name: user.full_name || values.email,
                })
              );
            }
          } catch {
            // Ignore if Credential Management API is unavailable or blocked
          }
        } else {
          localStorage.removeItem(SAVED_EMAIL_KEY);
        }
      }
      try {
        const account = await accountService.getActiveAccount();
        setActiveAccount(account);
      } catch {
        setActiveAccount(null);
      }
      setInitializing(false);

      const fromPath = (location.state as { from?: { pathname?: string } } | null)
        ?.from?.pathname;
      navigate(fromPath || ROUTES.DASHBOARD, { replace: true });
    } catch (err) {
      const msg = extractApiErrorMessage(err);
      if (
        axios.isAxiosError(err) &&
        err.response?.status === 403 &&
        msg.toLowerCase().includes("not verified")
      ) {
        setUnverifiedEmail(values.email);
      }
      setServerError(msg);
    }
  };

  return (
    <AuthLayout
      title="Sign In"
      subtitle="Access your PRIME EVOLVES trading workspace securely."
      headline="Welcome Back to Your Trading Workspace."
      description="Sign in with your verified credentials to access live market charts, isolated demo execution, and wallet controls."
      footer={
        <p className="text-center text-xs text-textSecondary">
          Need an account?{" "}
          <Link to={ROUTES.REGISTER} className="font-semibold text-champagne hover:underline">
            Create account
          </Link>
        </p>
      }
    >
      <form
        action="/login"
        method="post"
        autoComplete="on"
        onSubmit={handleSubmit(onSubmit)}
        className="space-y-4"
        noValidate
      >
        {serverError && (
          <div className="space-y-2">
            <ErrorBanner title="Sign in failed" message={serverError} />
            {unverifiedEmail && (
              <Link
                to={`${ROUTES.VERIFY_EMAIL}?email=${encodeURIComponent(unverifiedEmail)}`}
                state={{ email: unverifiedEmail }}
                className="inline-block text-xs font-semibold text-champagne hover:underline"
              >
                Verify your email with 6-digit OTP →
              </Link>
            )}
          </div>
        )}

        <div>
          <label htmlFor="email" className="block text-xs font-medium text-zinc-300">
            Email Address
          </label>
          <input
            id="email"
            type="email"
            autoComplete="username"
            placeholder="trader@example.com"
            {...register("email")}
            className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white placeholder:text-textSecondary focus:border-gold/50 focus:outline-none"
          />
          {errors.email && (
            <p className="mt-1 text-xs text-[#F05D5E]">{errors.email.message}</p>
          )}
        </div>

        <div>
          <label htmlFor="password" className="block text-xs font-medium text-zinc-300">
            Password
          </label>
          <div className="relative mt-1">
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              autoComplete="current-password"
              {...register("password")}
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
          {errors.password && (
            <p className="mt-1 text-xs text-[#F05D5E]">{errors.password.message}</p>
          )}
        </div>

        <div className="flex items-center justify-between text-xs">
          <label className="flex items-center gap-2 text-zinc-300">
            <input
              type="checkbox"
              {...register("remember_me")}
              className="rounded border-borderSubtle bg-obsidian"
            />
            <span>Remember me</span>
          </label>
          <Link
            to={ROUTES.FORGOT_PASSWORD}
            className="font-medium text-champagne hover:underline"
          >
            Forgot password?
          </Link>
        </div>

        <PrimaryButton
          type="submit"
          loading={isSubmitting}
          className="w-full py-2.5 text-sm"
        >
          {isSubmitting ? "Signing in..." : "Sign In"}
        </PrimaryButton>

        {googleQuery.data?.enabled ? (
          <a
            href="/api/v1/auth/google/login"
            className="flex w-full items-center justify-center gap-2 rounded-lg border border-borderSubtle bg-obsidianPanel px-4 py-2 text-xs font-semibold text-white hover:border-gold/40"
          >
            <span>Continue with Google</span>
          </a>
        ) : (
          <button
            type="button"
            disabled
            title={
              googleQuery.data?.message ??
              "Google OAuth requires server credentials configuration."
            }
            className="flex w-full cursor-not-allowed items-center justify-center gap-2 rounded-lg border border-borderSubtle bg-obsidianPanel px-4 py-2 text-xs font-medium text-textSecondary opacity-60"
          >
            <Lock className="h-3.5 w-3.5" />
            <span>Continue with Google (OAuth Not Configured)</span>
          </button>
        )}
      </form>
    </AuthLayout>
  );
}
