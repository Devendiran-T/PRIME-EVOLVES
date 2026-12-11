import { Suspense, lazy } from "react";
import { motion, useReducedMotion } from "framer-motion";
import { ArrowRight, Play } from "lucide-react";
import { Link } from "react-router-dom";
import { BRAND_CONFIG } from "../../constants/brand";
import { ROUTES } from "../../constants/routes";
import { GoldParticles } from "../animations/GoldParticles";
import { CamelArtwork } from "./CamelArtwork";
import { TradingChartPreview } from "./TradingChartPreview";

const ThreeMorphScene = lazy(() => import("../animations/ThreeMorphScene"));

export function HeroSection() {
  const prefersReducedMotion = useReducedMotion();

  return (
    <section className="relative overflow-hidden bg-[#050505]">
      {/* Subtle golden ambient lighting */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 bg-[radial-gradient(ellipse_70%_55%_at_50%_30%,rgba(214,169,79,0.14),transparent_72%)]"
      />
      <GoldParticles />
      <Suspense fallback={null}>
        <ThreeMorphScene
          intensity="hero"
          className="absolute inset-0 z-0 opacity-60"
        />
      </Suspense>

      <div className="relative mx-auto max-w-[1440px] px-4 pb-8 pt-6 sm:px-6 lg:px-8 lg:pb-12 lg:pt-10">
        <div className="grid items-center gap-6 lg:grid-cols-12">
          {/* Left: Golden Camel & Skyline */}
          <div className="order-2 lg:order-1 lg:col-span-3 lg:-ml-6 xl:-ml-8">
            <CamelArtwork />
          </div>

          {/* Center: Tagline, Brand Heading, Subtitle, CTAs */}
          <div className="order-1 relative z-20 text-center lg:order-2 lg:col-span-6">
            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.5, delay: 0.15 }}
              className="flex items-center justify-center gap-3"
            >
              <span className="h-px w-12 bg-gradient-to-r from-transparent to-gold/60 sm:w-20" />
              <p className="whitespace-nowrap text-[11px] font-semibold uppercase tracking-[0.34em] text-champagne">
                {BRAND_CONFIG.tagline}
              </p>
              <span className="h-px w-12 bg-gradient-to-l from-transparent to-gold/60 sm:w-20" />
            </motion.div>

            <motion.h1
              initial={prefersReducedMotion ? false : { opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.65, delay: 0.25 }}
              className="mt-3 text-4xl font-extrabold tracking-[0.06em] sm:text-5xl lg:whitespace-nowrap xl:text-[54px] xl:leading-[1.08]"
            >
              <span className="text-white">PRIME </span>
              <span className="pe-gold-gradient-text">EVOLVES</span>
            </motion.h1>

            <motion.p
              initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, delay: 0.35 }}
              className="mt-3 text-lg font-medium text-white sm:text-[22px]"
            >
              {BRAND_CONFIG.headline}
            </motion.p>

            <motion.p
              initial={prefersReducedMotion ? false : { opacity: 0, y: 12 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, delay: 0.45 }}
              className="mx-auto mt-3 max-w-md text-xs leading-relaxed text-[#B7B7B7] sm:text-sm"
            >
              Experience next-generation trading with powerful tools, real-time
              insights and unmatched performance.
            </motion.p>

            <motion.div
              initial={prefersReducedMotion ? false : { opacity: 0, y: 14 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, delay: 0.55 }}
              className="mt-7 flex flex-col items-center justify-center gap-3.5 sm:flex-row"
            >
              <Link
                to={ROUTES.TERMINAL}
                className="pe-gold-button pe-btn-shine group inline-flex w-full items-center justify-center gap-2 rounded-full px-7 py-3 text-xs font-bold tracking-wide sm:w-auto"
              >
                <span>Start Trading</span>
                <ArrowRight className="h-3.5 w-3.5 transition-transform duration-200 group-hover:translate-x-1" />
              </Link>

              <Link
                to={ROUTES.TERMINAL}
                className="inline-flex w-full items-center justify-center gap-2 rounded-full border border-white/25 bg-[#0e0e10]/90 px-7 py-3 text-xs font-semibold text-white transition-colors hover:border-gold/60 hover:bg-white/5 sm:w-auto"
              >
                <span>Explore Platform</span>
                <Play className="h-3 w-3 text-white" />
              </Link>
            </motion.div>
          </div>

          {/* Right: Angled BTC/USDT Chart Display */}
          <div className="order-3 lg:col-span-3 lg:-mr-6 xl:-mr-8">
            <TradingChartPreview />
          </div>
        </div>
      </div>
    </section>
  );
}
