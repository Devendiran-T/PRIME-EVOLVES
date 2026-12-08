import { zodResolver } from "@hookform/resolvers/zod";
import { useQuery } from "@tanstack/react-query";
import { Eye, EyeOff, Lock } from "lucide-react";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { Link, useNavigate, useSearchParams } from "react-router-dom";
import { z } from "zod";
import { ErrorBanner } from "../../components/common/ErrorBanner";
import { PrimaryButton } from "../../components/common/PrimaryButton";
import { PasswordStrengthMeter } from "../../components/forms/PasswordStrengthMeter";
import { AuthLayout } from "../../components/layout/AuthLayout";
import {
  COUNTRY_OPTIONS,
  findCountryByName,
  validatePhoneForCountry,
} from "../../constants/countries";
import { ROUTES } from "../../constants/routes";
import { extractApiErrorMessage } from "../../services/apiClient";
import { authService } from "../../services/authService";

const registerSchema = z
  .object({
    full_name: z.string().min(2, "Full name must be at least 2 characters"),
    email: z.string().email("Enter a valid email address"),
    country: z.string().min(2, "Country is required"),
    country_code: z.string().min(1, "Dial code is required").max(8),
    phone: z.string().optional(),
    password: z
      .string()
      .min(8, "Password must be at least 8 characters")
      .regex(/[A-Z]/, "Must contain an uppercase letter")
      .regex(/[a-z]/, "Must contain a lowercase letter")
      .regex(/\d/, "Must contain a number")
      .regex(/[^A-Za-z0-9]/, "Must contain a special character"),
    confirm_password: z.string(),
    terms_accepted: z.literal(true, {
      errorMap: () => ({ message: "You must accept the terms and privacy policy" }),
    }),
  })
  .superRefine((data, ctx) => {
    if (data.password !== data.confirm_password) {
      ctx.addIssue({
        code: z.ZodIssueCode.custom,
        message: "Passwords do not match",
        path: ["confirm_password"],
      });
    }
    if (data.phone) {
      const phoneErr = validatePhoneForCountry(data.phone, data.country);
      if (phoneErr) {
        ctx.addIssue({
          code: z.ZodIssueCode.custom,
          message: phoneErr,
          path: ["phone"],
        });
      }
    }
  });

type RegisterFormValues = z.infer<typeof registerSchema>;

export function RegisterPage() {
  const navigate = useNavigate();
  const [searchParams] = useSearchParams();
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);

  const googleQuery = useQuery({
    queryKey: ["google-oauth-status"],
    queryFn: () => authService.getGoogleOAuthStatus(),
    retry: false,
  });

  const {
    register,
    handleSubmit,
    setValue,
    watch,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    mode: "onChange",
    defaultValues: {
      country: "United Kingdom",
      country_code: "+44",
      email: searchParams.get("email") ?? "",
    },
  });

  const passwordValue = watch("password") ?? "";

  const handleCountryChange = (countryName: string) => {
    setValue("country", countryName, { shouldValidate: true });
    const match = findCountryByName(countryName);
    if (match) {
      setValue("country_code", match.dialCode, { shouldValidate: true });
    }
  };

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      const res = await authService.register({
        ...values,
        phone: values.phone?.trim() || undefined,
      });

      if (typeof window !== "undefined") {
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
                name: values.full_name,
              })
            );
          }
        } catch {
          // Ignore if Credential Management API is unavailable
        }
      }

      navigate(
        `${ROUTES.VERIFY_EMAIL}?email=${encodeURIComponent(res.email)}`,
        {
          replace: true,
          state: {
            email: res.email,
            devOtp: res.dev_verification_otp ?? null,
            devToken: res.dev_verification_token ?? null,
            cooldownSeconds: res.resend_cooldown_seconds ?? 60,
          },
        }
      );
    } catch (err) {
      setServerError(extractApiErrorMessage(err));
    }
  };

  return (
    <AuthLayout
      title="Create Account"
      subtitle="Register and verify your email with a 6-digit OTP to unlock your $10,000 Demo workspace."
      headline="Start with a $10,000 Virtual Demo Account."
      description="Create your PRIME EVOLVES profile in under a minute with bank-grade security, isolated market feeds, and instant demo practice."
      footer={
        <p className="text-center text-xs text-textSecondary">
          Already have an account?{" "}
          <Link to={ROUTES.LOGIN} className="font-semibold text-champagne hover:underline">
            Login
          </Link>
        </p>
      }
    >
      <form
        method="post"
        autoComplete="on"
        onSubmit={handleSubmit(onSubmit)}
        className="space-y-4"
        noValidate
      >
        {serverError && (
          <ErrorBanner title="Registration failed" message={serverError} />
        )}

        <div>
          <label htmlFor="full_name" className="block text-xs font-medium text-zinc-300">
            Full Name
          </label>
          <input
            id="full_name"
            type="text"
            autoComplete="name"
            placeholder="Alex Morgan"
            {...register("full_name")}
            className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white placeholder:text-textSecondary focus:border-gold/50 focus:outline-none"
          />
          {errors.full_name && (
            <p className="mt-1 text-xs text-[#F05D5E]">{errors.full_name.message}</p>
          )}
        </div>

        <div>
          <label htmlFor="email" className="block text-xs font-medium text-zinc-300">
            Email Address
          </label>
          <input
            id="email"
            type="email"
            autoComplete="email"
            placeholder="trader@example.com"
            {...register("email")}
            className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white placeholder:text-textSecondary focus:border-gold/50 focus:outline-none"
          />
          {errors.email && (
            <p className="mt-1 text-xs text-[#F05D5E]">{errors.email.message}</p>
          )}
        </div>

        <div className="grid gap-3 sm:grid-cols-12">
          <div className="sm:col-span-5">
            <label htmlFor="country" className="block text-xs font-medium text-zinc-300">
              Country
            </label>
            <select
              id="country"
              autoComplete="country-name"
              {...register("country")}
              onChange={(e) => handleCountryChange(e.target.value)}
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white focus:border-gold/50 focus:outline-none"
            >
              {COUNTRY_OPTIONS.map((c) => (
                <option key={c.code} value={c.name}>
                  {c.name}
                </option>
              ))}
            </select>
            {errors.country && (
              <p className="mt-1 text-xs text-[#F05D5E]">{errors.country.message}</p>
            )}
          </div>

          <div className="sm:col-span-3">
            <label htmlFor="country_code" className="block text-xs font-medium text-zinc-300">
              Code
            </label>
            <input
              id="country_code"
              type="text"
              autoComplete="tel-country-code"
              {...register("country_code")}
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 font-mono text-sm text-white focus:border-gold/50 focus:outline-none"
            />
            {errors.country_code && (
              <p className="mt-1 text-xs text-[#F05D5E]">{errors.country_code.message}</p>
            )}
          </div>

          <div className="sm:col-span-4">
            <label htmlFor="phone" className="block text-xs font-medium text-zinc-300">
              Phone Number
            </label>
            <input
              id="phone"
              type="tel"
              autoComplete="tel-national"
              placeholder="7700900123"
              {...register("phone")}
              className="mt-1 w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 text-sm text-white placeholder:text-textSecondary focus:border-gold/50 focus:outline-none"
            />
            {errors.phone && (
              <p className="mt-1 text-xs text-[#F05D5E]">{errors.phone.message}</p>
            )}
          </div>
        </div>

        <div>
          <label htmlFor="password" className="block text-xs font-medium text-zinc-300">
            Password
          </label>
          <div className="relative mt-1">
            <input
              id="password"
              type={showPassword ? "text" : "password"}
              autoComplete="new-password"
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
          <PasswordStrengthMeter password={passwordValue} />
        </div>

        <div>
          <label
            htmlFor="confirm_password"
            className="block text-xs font-medium text-zinc-300"
          >
            Confirm Password
          </label>
          <div className="relative mt-1">
            <input
              id="confirm_password"
              type={showConfirmPassword ? "text" : "password"}
              autoComplete="new-password"
              {...register("confirm_password")}
              className="w-full rounded-lg border border-borderSubtle bg-obsidian px-3 py-2 pr-10 text-sm text-white focus:border-gold/50 focus:outline-none"
            />
            <button
              type="button"
              aria-label={
                showConfirmPassword ? "Hide confirm password" : "Show confirm password"
              }
              onClick={() => setShowConfirmPassword((v) => !v)}
              className="absolute inset-y-0 right-2.5 flex items-center text-textSecondary hover:text-white"
            >
              {showConfirmPassword ? (
                <EyeOff className="h-4 w-4" />
              ) : (
                <Eye className="h-4 w-4" />
              )}
            </button>
          </div>
          {errors.confirm_password && (
            <p className="mt-1 text-xs text-[#F05D5E]">
              {errors.confirm_password.message}
            </p>
          )}
        </div>

        <label className="flex items-start gap-2.5 text-xs text-zinc-300">
          <input
            type="checkbox"
            {...register("terms_accepted")}
            className="mt-0.5 rounded border-borderSubtle bg-obsidian"
          />
          <span>
            I accept the PRIME EVOLVES Terms of Service, Privacy Policy, and Risk Disclosure.
          </span>
        </label>
        {errors.terms_accepted && (
          <p className="text-xs text-[#F05D5E]">{errors.terms_accepted.message}</p>
        )}

        <PrimaryButton
          type="submit"
          loading={isSubmitting}
          className="w-full py-2.5 text-sm"
        >
          {isSubmitting ? "Creating account..." : "Create Account"}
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
