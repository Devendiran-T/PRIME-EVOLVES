import { Suspense, lazy, type ReactNode } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { Lock, ShieldCheck, Sparkles } from "lucide-react";
import { BRAND_CONFIG } from "../../constants/brand";
import { BrandLogo } from "../common/BrandLogo";
import { Card } from "../common/Card";
import { PublicHeader } from "./PublicHeader";

const ThreeMorphScene = lazy(() => import("../animations/ThreeMorphScene"));

interface AuthLayoutProps {
  title: string;
  subtitle?: string;
  headline?: string;
  description?: string;
  children: ReactNode;
  footer?: ReactNode;
  split?: boolean;
}

export function AuthLayout({
  title,
  subtitle,
  headline = "Precision Market Access, Built on Isolated Security.",
  description = "Access LIVE and OTC market feeds, instant Demo execution, and institutional-grade account protection.",
  children,
  footer,
  split = true,
}: AuthLayoutProps) {
  const prefersReducedMotion = useReducedMotion();

  return (
    <div className="min-h-screen bg-obsidian text-white">
      <PublicHeader />
      <main className="mx-auto flex max-w-6xl items-center justify-center px-4 py-10 sm:px-6 lg:py-14">
        {split ? (
          <div className="grid w-full items-stretch gap-6 lg:grid-cols-12">
            {/* Left Showcase Column */}
            <motion.section
              initial={prefersReducedMotion ? false : { opacity: 0, x: -12 }}
              animate={{ opacity: 1, x: 0 }}
              transition={{ duration: 0.35 }}
              className="relative hidden flex-col justify-between overflow-hidden rounded-2xl border border-gold/25 bg-gradient-to-br from-obsidianCard via-obsidianSecondary to-obsidian p-8 lg:col-span-5 lg:flex"
            >
              <div
                aria-hidden="true"
                className="pointer-events-none absolute -right-16 -top-16 h-64 w-64 rounded-full bg-gold/15 blur-3xl"
              />
              <div
                aria-hidden="true"
                className="pointer-events-none absolute -bottom-20 -left-16 h-56 w-56 rounded-full bg-[#20C997]/10 blur-3xl"
              />
              <Suspense fallback={null}>
                <ThreeMorphScene
                  intensity="auth"
                  className="absolute inset-0 z-0 opacity-45"
                />
              </Suspense>

              <div className="relative space-y-5">
                <BrandLogo />
                <p className="text-[11px] font-semibold uppercase tracking-[0.3em] text-champagne">
                  {BRAND_CONFIG.tagline}
                </p>
                <h2 className="text-2xl font-bold leading-snug text-white">
                  {headline}
                </h2>
                <p className="text-xs leading-relaxed text-textSecondary">
                  {description}
                </p>
              </div>

              <div className="relative mt-8 space-y-3 border-t border-borderSubtle pt-6 text-xs">
                <div className="flex items-start gap-3">
                  <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-gold" />
                  <div>
                    <p className="font-semibold text-white">
                      Rotating HttpOnly Sessions & Hashing
                    </p>
                    <p className="text-[11px] text-textSecondary">
                      Passwords are hashed with bcrypt; OTPs and reset tokens are hashed and single-use.
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <Sparkles className="mt-0.5 h-4 w-4 shrink-0 text-[#20C997]" />
                  <div>
                    <p className="font-semibold text-white">
                      $10,000 Virtual Demo Workspace
                    </p>
                    <p className="text-[11px] text-textSecondary">
                      Practice risk-free on real-time charts before any live authorization.
                    </p>
                  </div>
                </div>
                <div className="flex items-start gap-3">
                  <Lock className="mt-0.5 h-4 w-4 shrink-0 text-champagne" />
                  <div>
                    <p className="font-semibold text-white">
                      Zero Fabricated Feeds
                    </p>
                    <p className="text-[11px] text-textSecondary">
                      Strict LIVE vs. OTC market isolation with transparent feed status.
                    </p>
                  </div>
                </div>
              </div>
            </motion.section>

            {/* Right Form Column */}
            <motion.section
              initial={prefersReducedMotion ? false : { opacity: 0, y: 10 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.35 }}
              className="lg:col-span-7"
            >
              <Card title={title} subtitle={subtitle} className="p-6 sm:p-8">
                {children}
                {footer && <div className="mt-5">{footer}</div>}
              </Card>
            </motion.section>
          </div>
        ) : (
          <div className="w-full max-w-md">
            <Card title={title} subtitle={subtitle} className="p-6">
              {children}
              {footer && <div className="mt-4">{footer}</div>}
            </Card>
          </div>
        )}
      </main>
    </div>
  );
}
