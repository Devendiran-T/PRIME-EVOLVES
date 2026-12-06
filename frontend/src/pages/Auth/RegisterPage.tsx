import { zodResolver } from "@hookform/resolvers/zod";
import { Eye, EyeOff } from "lucide-react";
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

const registerSchema = z
  .object({
    full_name: z.string().min(2, "Full name must be at least 2 characters"),
    email: z.string().email("Enter a valid email address"),
    country: z.string().min(2, "Country is required"),
    phone: z.string().optional(),
    password: z
      .string()
      .min(10, "Password must be at least 10 characters")
      .regex(/[A-Z]/, "Must contain an uppercase letter")
      .regex(/[a-z]/, "Must contain a lowercase letter")
      .regex(/\d/, "Must contain a number")
      .regex(/[^A-Za-z0-9]/, "Must contain a special character"),
    confirm_password: z.string(),
    terms_accepted: z.literal(true, {
      errorMap: () => ({ message: "You must accept the terms and conditions" }),
    }),
  })
  .refine((data) => data.password === data.confirm_password, {
    message: "Passwords do not match",
    path: ["confirm_password"],
  });

type RegisterFormValues = z.infer<typeof registerSchema>;

export function RegisterPage() {
  const [searchParams] = useSearchParams();
  const [showPassword, setShowPassword] = useState(false);
  const [serverError, setServerError] = useState<string | null>(null);
  const [devToken, setDevToken] = useState<string | null>(null);
  const [registeredEmail, setRegisteredEmail] = useState<string | null>(null);

  const {
    register,
    handleSubmit,
    formState: { errors, isSubmitting },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerSchema),
    defaultValues: {
      country: "United Kingdom",
      email: searchParams.get("email") ?? "",
    },
  });

  const onSubmit = async (values: RegisterFormValues) => {
    setServerError(null);
    try {
      const res = await authService.register({
        ...values,
        phone: values.phone || undefined,
      });
      setRegisteredEmail(res.email);
      setDevToken(res.dev_verification_token ?? null);
    } catch (err) {
      setServerError(extractApiErrorMessage(err));
    }
  };

  return (
    <div className="min-h-screen bg-canvas text-slate-100">
      <PublicHeader />
      <main className="mx-auto flex max-w-md flex-col justify-center px-4 py-12">
        <Card
          title="Create Account"
          subtitle="Open a verified profile to access isolated demo trading."
        >
          {registeredEmail ? (
            <div className="space-y-4 text-sm">
              <div className="rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-4 text-emerald-200">
                Account created for <strong>{registeredEmail}</strong>. Please
                verify your email address before signing in.
              </div>
              {devToken && (
                <div className="rounded-lg border border-amber-500/30 bg-amber-500/10 p-3 text-xs text-amber-200">
                  <p className="font-medium">Development Verification Token:</p>
                  <code className="mt-1 block break-all font-mono">
                    {devToken}
                  </code>
                  <Link
                    to={`${ROUTES.VERIFY_EMAIL}?token=${encodeURIComponent(devToken)}`}
                    className="mt-2 inline-block font-semibold text-accent hover:underline"
                  >
                    Verify Email Now →
                  </Link>
                </div>
              )}
              <Link
                to={ROUTES.VERIFY_EMAIL}
                className="block w-full rounded-lg bg-accent px-4 py-2 text-center text-sm font-semibold text-slate-950 hover:bg-accentHover"
              >
                Go to Email Verification
              </Link>
            </div>
          ) : (
            <form onSubmit={handleSubmit(onSubmit)} className="space-y-4" noValidate>
              {serverError && (
                <ErrorBanner title="Registration failed" message={serverError} />
              )}

              <div>
                <label htmlFor="full_name" className="block text-xs font-medium text-slate-300">
                  Full Name
                </label>
                <input
                  id="full_name"
                  type="text"
                  {...register("full_name")}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
                {errors.full_name && (
                  <p className="mt-1 text-xs text-rose-400">{errors.full_name.message}</p>
                )}
              </div>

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

              <div className="grid gap-3 sm:grid-cols-2">
                <div>
                  <label htmlFor="country" className="block text-xs font-medium text-slate-300">
                    Country
                  </label>
                  <input
                    id="country"
                    type="text"
                    {...register("country")}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                  />
                  {errors.country && (
                    <p className="mt-1 text-xs text-rose-400">{errors.country.message}</p>
                  )}
                </div>
                <div>
                  <label htmlFor="phone" className="block text-xs font-medium text-slate-300">
                    Phone (Optional)
                  </label>
                  <input
                    id="phone"
                    type="tel"
                    {...register("phone")}
                    className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                  />
                </div>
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

              <div>
                <label htmlFor="confirm_password" className="block text-xs font-medium text-slate-300">
                  Confirm Password
                </label>
                <input
                  id="confirm_password"
                  type={showPassword ? "text" : "password"}
                  {...register("confirm_password")}
                  className="mt-1 w-full rounded-lg border border-borderSubtle bg-canvas px-3 py-2 text-sm text-slate-100"
                />
                {errors.confirm_password && (
                  <p className="mt-1 text-xs text-rose-400">
                    {errors.confirm_password.message}
                  </p>
                )}
              </div>

              <label className="flex items-start gap-2 text-xs text-slate-300">
                <input
                  type="checkbox"
                  {...register("terms_accepted")}
                  className="mt-0.5 rounded border-borderSubtle bg-canvas"
                />
                <span>I accept the platform Terms & Conditions and Risk Disclosure.</span>
              </label>
              {errors.terms_accepted && (
                <p className="text-xs text-rose-400">{errors.terms_accepted.message}</p>
              )}

              <button
                type="submit"
                disabled={isSubmitting}
                className="w-full rounded-lg bg-accent px-4 py-2 text-sm font-semibold text-slate-950 hover:bg-accentHover disabled:opacity-60"
              >
                {isSubmitting ? "Creating account..." : "Create Demo Account"}
              </button>
            </form>
          )}

          <p className="mt-4 text-center text-xs text-slate-400">
            Already registered?{" "}
            <Link to={ROUTES.LOGIN} className="text-accent hover:underline">
              Sign in
            </Link>
          </p>
        </Card>
      </main>
    </div>
  );
}
