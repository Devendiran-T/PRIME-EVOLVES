import { ArrowRight } from "lucide-react";
import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { ScrollReveal } from "../animations/ScrollReveal";
import { LaptopShowcase } from "./LaptopShowcase";
import { StatisticsPanel } from "./StatisticsPanel";

export function TradingPotential() {
  return (
    <section
      id="trading"
      className="relative overflow-hidden bg-[#050505] py-10 lg:py-16"
    >
      <div className="mx-auto max-w-[1400px] px-4 sm:px-6 lg:px-10">
        <div className="grid grid-cols-1 items-center gap-8 lg:grid-cols-12">
          {/* Left Copy */}
          <ScrollReveal direction="left" className="lg:col-span-4">
            <span className="text-xs font-semibold uppercase tracking-[0.26em] text-champagne">
              TRADE SMARTER
            </span>
            <h2 className="mt-2.5 text-3xl font-extrabold leading-[1.12] tracking-tight text-white sm:text-4xl xl:text-[42px]">
              <span className="block text-zinc-200">Unlock Your</span>
              <span className="pe-gold-gradient-text">Trading</span>{" "}
              <span className="text-white">Potential</span>
            </h2>
            <p className="mt-4 max-w-sm text-sm leading-relaxed text-zinc-300">
              Join a global community of traders and investors who choose Prime
              Evolves for a superior trading experience.
            </p>

            <div className="mt-6">
              <Link
                to={ROUTES.REGISTER}
                className="pe-gold-button pe-btn-shine group inline-flex items-center gap-2 rounded-full px-7 py-3 text-xs font-bold tracking-wide"
              >
                <span>Get Started</span>
                <ArrowRight className="h-3.5 w-3.5 transition-transform duration-200 group-hover:translate-x-1" />
              </Link>
            </div>
          </ScrollReveal>

          {/* Center Laptop Visual */}
          <div className="lg:col-span-5">
            <LaptopShowcase />
          </div>

          {/* Right Stats Card */}
          <div className="lg:col-span-3">
            <StatisticsPanel />
          </div>
        </div>
      </div>
    </section>
  );
}
