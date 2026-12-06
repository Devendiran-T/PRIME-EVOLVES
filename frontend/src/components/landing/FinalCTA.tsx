import { ArrowRight, Play } from "lucide-react";
import { Link } from "react-router-dom";
import { BRAND_CONFIG } from "../../constants/brand";
import { ROUTES } from "../../constants/routes";
import { ScrollReveal } from "../animations/ScrollReveal";
import { CamelMark } from "../common/BrandLogo";

export function FinalCTA() {
  return (
    <section
      id="about"
      className="relative overflow-hidden bg-[#050505] py-16 lg:py-24"
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_at_center,rgba(212,175,55,0.12),transparent_65%)]"
      />

      <div className="relative mx-auto max-w-5xl px-4 sm:px-6 lg:px-8">
        <ScrollReveal>
          <div className="rounded-3xl border border-gold/25 bg-gradient-to-b from-[#15130f] to-[#0a0a0b] p-8 text-center shadow-[0_24px_80px_rgba(0,0,0,0.8)] sm:p-12">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl border border-gold/30 bg-gold/10">
              <CamelMark className="h-8 w-8" />
            </div>

            <div className="mt-5 text-[11px] font-semibold uppercase tracking-[0.35em] text-champagne">
              {BRAND_CONFIG.tagline}
            </div>

            <h2 className="mt-3 text-3xl font-bold tracking-tight text-white sm:text-5xl">
              Your Trading Journey{" "}
              <span className="bg-gradient-to-r from-gold via-champagne to-gold bg-clip-text text-transparent">
                Starts Here.
              </span>
            </h2>

            <p className="mx-auto mt-4 max-w-2xl text-sm leading-relaxed text-zinc-400 sm:text-base">
              Open your PRIME EVOLVES demo account in seconds and explore real-time
              charts, technical indicators, and multi-market execution in a secure sandbox.
            </p>

            <div className="mt-8 flex flex-col items-center justify-center gap-3.5 sm:flex-row">
              <Link
                to={ROUTES.REGISTER}
                className="inline-flex w-full items-center justify-center gap-2 rounded-full bg-gradient-to-r from-gold via-champagne to-gold px-7 py-3.5 text-sm font-semibold text-black shadow-[0_0_30px_rgba(212,175,55,0.3)] transition hover:brightness-110 sm:w-auto"
              >
                Create Free Demo Account
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link
                to={ROUTES.TERMINAL}
                className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-white/20 bg-white/[0.04] px-7 py-3.5 text-sm font-semibold text-white transition hover:border-gold/50 hover:bg-white/[0.08] sm:w-auto"
              >
                <Play className="h-4 w-4 text-gold" />
                Launch Trading Terminal
              </Link>
            </div>
          </div>
        </ScrollReveal>
      </div>
    </section>
  );
}
