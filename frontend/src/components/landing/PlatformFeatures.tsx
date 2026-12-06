import {
  CandlestickChart,
  Cpu,
  Layers,
  Lock,
  PenTool,
  Sliders,
} from "lucide-react";
import { ScrollReveal } from "../animations/ScrollReveal";

const CAPABILITIES = [
  {
    icon: CandlestickChart,
    title: "Multi-Timeframe Live Charts",
    description:
      "Hardware-accelerated TradingView Lightweight Charts with smooth zoom, crosshair precision, and real-time candle streaming.",
  },
  {
    icon: Sliders,
    title: "Technical Indicator Suite",
    description:
      "Overlay SMA, EMA, WMA, VWAP, Ichimoku, Parabolic SAR, Bollinger Bands, and dedicated RSI, MACD, Stochastic, and ATR oscillators.",
  },
  {
    icon: PenTool,
    title: "Persistent Drawing Workspace",
    description:
      "Plot trendlines, Fibonacci retracements, support/resistance levels, and chart annotations saved automatically per instrument.",
  },
  {
    icon: Layers,
    title: "Strict LIVE & OTC Isolation",
    description:
      "Dedicated feed pipelines keep LIVE exchange quotes and OTC synthetic feeds strictly separated with clear source labeling.",
  },
  {
    icon: Cpu,
    title: "Fixed-Expiry Demo Engine",
    description:
      "Practice CALL and PUT execution with configurable expiry timers, entry/exit price capture, and transparent virtual settlement.",
  },
  {
    icon: Lock,
    title: "Security-First Architecture",
    description:
      "Role-based access control, JWT authentication, and backend-enforced sandbox boundaries protect account integrity.",
  },
];

export function PlatformFeatures() {
  return (
    <section
      id="platforms"
      className="relative bg-[#050505] py-16 lg:py-24"
    >
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-x-0 top-0 h-px bg-gradient-to-r from-transparent via-gold/20 to-transparent"
      />

      <div className="mx-auto max-w-7xl px-4 sm:px-6 lg:px-8">
        <ScrollReveal className="mx-auto max-w-2xl text-center">
          <span className="text-xs font-semibold uppercase tracking-[0.26em] text-gold">
            ENGINEERED FOR PRECISION
          </span>
          <h2 className="mt-2.5 text-3xl font-bold tracking-tight text-white sm:text-4xl">
            A Terminal Built for Modern Execution
          </h2>
          <p className="mt-3 text-sm text-zinc-400 sm:text-base">
            Every component—from WebSocket market ingestion to chart analysis and simulated
            settlement—is crafted for clarity, speed, and reliability.
          </p>
        </ScrollReveal>

        <div className="mt-12 grid grid-cols-1 gap-5 md:grid-cols-2 lg:grid-cols-3">
          {CAPABILITIES.map((cap, idx) => {
            const Icon = cap.icon;
            return (
              <ScrollReveal key={cap.title} delay={idx * 0.05}>
                <div className="group h-full rounded-2xl border border-white/10 bg-obsidianCard/75 p-6 transition duration-300 hover:border-gold/35 hover:bg-[#141310]">
                  <div className="flex h-11 w-11 items-center justify-center rounded-xl border border-gold/25 bg-gold/10 text-gold transition group-hover:bg-gold/15">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="mt-4 text-base font-semibold text-white">
                    {cap.title}
                  </h3>
                  <p className="mt-2 text-sm leading-relaxed text-zinc-400">
                    {cap.description}
                  </p>
                </div>
              </ScrollReveal>
            );
          })}
        </div>
      </div>
    </section>
  );
}
