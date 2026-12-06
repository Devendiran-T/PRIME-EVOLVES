import { ArrowRight, BookOpen, Compass, LineChart } from "lucide-react";
import { Link } from "react-router-dom";
import { ROUTES } from "../../constants/routes";
import { ScrollReveal } from "../animations/ScrollReveal";

const LEARNING_TRACKS = [
  {
    icon: LineChart,
    tag: "FOUNDATIONS",
    title: "Market Structure & Candlesticks",
    description:
      "Learn how multi-timeframe price action, volatility regimes, and session liquidity shape fixed-expiry setups.",
    cta: "Practice in Demo",
    to: ROUTES.TERMINAL,
  },
  {
    icon: Compass,
    tag: "TECHNICAL ANALYSIS",
    title: "Indicators & Drawing Workflows",
    description:
      "Combine trend overlays like EMA and Ichimoku with momentum oscillators and Fibonacci levels without chart clutter.",
    cta: "Open Chart Studio",
    to: ROUTES.TERMINAL,
  },
  {
    icon: BookOpen,
    tag: "DISCIPLINE",
    title: "Risk Sizing & Sandbox Testing",
    description:
      "Test strategies in an isolated virtual balance environment with full trade history and settlement audit trails.",
    cta: "Create Demo Account",
    to: ROUTES.REGISTER,
  },
];

export function EducationSection() {
  return (
    <section
      id="education"
      className="relative bg-[#070708] py-16 lg:py-24"
    >
      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <ScrollReveal className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div>
            <span className="text-xs font-semibold uppercase tracking-[0.26em] text-gold">
              TRADING ACADEMY
            </span>
            <h2 className="mt-2.5 text-3xl font-bold tracking-tight text-white sm:text-4xl">
              Sharpen Your Edge Before You Trade
            </h2>
            <p className="mt-3 max-w-2xl text-sm text-zinc-400 sm:text-base">
              Build structured market habits using analytical tools and risk-free demo
              execution—no guaranteed signals, just disciplined analysis.
            </p>
          </div>
        </ScrollReveal>

        <div className="mt-10 grid grid-cols-1 gap-6 md:grid-cols-3">
          {LEARNING_TRACKS.map((track, idx) => {
            const Icon = track.icon;
            return (
              <ScrollReveal key={track.title} delay={idx * 0.08}>
                <div className="flex h-full flex-col justify-between rounded-2xl border border-white/10 bg-obsidianCard/80 p-6 transition hover:border-gold/35">
                  <div>
                    <div className="flex items-center justify-between">
                      <span className="text-[11px] font-semibold tracking-[0.2em] text-gold">
                        {track.tag}
                      </span>
                      <Icon className="h-5 w-5 text-champagne" />
                    </div>
                    <h3 className="mt-4 text-lg font-semibold text-white">
                      {track.title}
                    </h3>
                    <p className="mt-2 text-sm leading-relaxed text-zinc-400">
                      {track.description}
                    </p>
                  </div>

                  <Link
                    to={track.to}
                    className="mt-6 inline-flex items-center gap-1.5 text-xs font-semibold text-champagne transition hover:text-gold"
                  >
                    {track.cta}
                    <ArrowRight className="h-3.5 w-3.5" />
                  </Link>
                </div>
              </ScrollReveal>
            );
          })}
        </div>
      </div>
    </section>
  );
}
