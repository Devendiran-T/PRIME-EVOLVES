import { Activity, ArrowDownRight, ArrowUpRight, ShieldCheck } from "lucide-react";
import { FloatingElements } from "../animations/FloatingElements";
import { CamelMark } from "../common/BrandLogo";

const TERMINAL_BARS = [
  { x: 16, o: 96, c: 82, h: 74, l: 102, up: true },
  { x: 34, o: 82, c: 88, h: 78, l: 94, up: false },
  { x: 52, o: 88, c: 72, h: 66, l: 92, up: true },
  { x: 70, o: 72, c: 64, h: 58, l: 78, up: true },
  { x: 88, o: 64, c: 70, h: 60, l: 76, up: false },
  { x: 106, o: 70, c: 54, h: 48, l: 74, up: true },
  { x: 124, o: 54, c: 58, h: 46, l: 64, up: false },
  { x: 142, o: 58, c: 42, h: 36, l: 62, up: true },
  { x: 160, o: 42, c: 34, h: 28, l: 48, up: true },
  { x: 178, o: 34, c: 40, h: 30, l: 46, up: false },
  { x: 196, o: 40, c: 24, h: 18, l: 44, up: true },
  { x: 214, o: 24, c: 16, h: 10, l: 30, up: true },
];

export function LaptopShowcase() {
  return (
    <div className="relative mx-auto flex w-full max-w-[540px] items-center justify-center py-8 [perspective:1100px]">
      {/* Glowing golden orbital light rings */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute inset-0 flex items-center justify-center"
      >
        <div className="h-56 w-[104%] -rotate-6 rounded-full border border-gold/45 shadow-[0_0_55px_rgba(212,175,55,0.35)]" />
        <div className="absolute h-44 w-[96%] rotate-[7deg] rounded-full border border-champagne/35 shadow-[0_0_40px_rgba(245,230,179,0.25)]" />
        <div className="absolute -bottom-2 h-24 w-[82%] rounded-full bg-gold/20 blur-3xl" />
      </div>

      <FloatingElements className="relative z-10 w-full lg:[transform:rotateY(-7deg)_rotateX(5deg)]">
        {/* Laptop Screen */}
        <div className="mx-auto w-[92%] overflow-hidden rounded-t-2xl border border-gold/35 bg-[#0b0b0c] shadow-[0_28px_80px_rgba(0,0,0,0.9)]">
          {/* Camera bezel */}
          <div className="flex items-center justify-between border-b border-white/10 bg-[#121214] px-3.5 py-2">
            <div className="flex items-center gap-2">
              <CamelMark className="h-4 w-4" />
              <span className="text-[10px] font-semibold tracking-[0.16em] text-champagne">
                PRIME EVOLVES
              </span>
            </div>
            <div className="flex items-center gap-2">
              <span className="inline-flex items-center gap-1 rounded-full border border-gold/25 bg-gold/10 px-2 py-0.5 text-[9px] font-semibold text-gold">
                <ShieldCheck className="h-2.5 w-2.5" />
                DEMO SANDBOX
              </span>
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
            </div>
          </div>

          {/* Terminal interior */}
          <div className="grid grid-cols-12 gap-2.5 p-3 sm:p-4">
            {/* Chart canvas */}
            <div className="col-span-8 rounded-xl border border-white/10 bg-[#070708] p-2.5">
              <div className="mb-2 flex items-center justify-between text-[10px]">
                <div className="flex items-center gap-1.5 font-semibold text-white">
                  <Activity className="h-3 w-3 text-gold" />
                  <span>MULTI-MARKET FEED</span>
                </div>
                <span className="rounded bg-white/5 px-1.5 py-0.5 text-[9px] text-zinc-400">
                  LIVE · OTC
                </span>
              </div>

              <svg
                viewBox="0 0 232 115"
                className="h-36 w-full sm:h-40"
                role="img"
                aria-label="PRIME EVOLVES terminal chart preview"
              >
                <defs>
                  <linearGradient id="laptopTrend" x1="0" y1="0" x2="1" y2="0">
                    <stop offset="0%" stopColor="#9C7A2B" />
                    <stop offset="50%" stopColor="#D4AF37" />
                    <stop offset="100%" stopColor="#F5E6B3" />
                  </linearGradient>
                </defs>
                {[28, 56, 84].map((y) => (
                  <line
                    key={y}
                    x1="8"
                    y1={y}
                    x2="226"
                    y2={y}
                    stroke="rgba(255,255,255,0.05)"
                    strokeDasharray="3 3"
                  />
                ))}
                <path
                  d="M 16 95 Q 76 74 128 56 T 218 20"
                  fill="none"
                  stroke="url(#laptopTrend)"
                  strokeWidth="1.7"
                  opacity="0.85"
                />
                {TERMINAL_BARS.map((bar) => {
                  const color = bar.up ? "#22C55E" : "#EF4444";
                  const top = Math.min(bar.o, bar.c);
                  const height = Math.max(Math.abs(bar.c - bar.o), 4);
                  return (
                    <g key={bar.x}>
                      <line
                        x1={bar.x}
                        y1={bar.h}
                        x2={bar.x}
                        y2={bar.l}
                        stroke={color}
                        strokeWidth="1.4"
                      />
                      <rect
                        x={bar.x - 4}
                        y={top}
                        width="8"
                        height={height}
                        rx="1.5"
                        fill={color}
                      />
                    </g>
                  );
                })}
              </svg>
            </div>

            {/* Execution sidebar */}
            <div className="col-span-4 flex flex-col justify-between rounded-xl border border-white/10 bg-[#101013] p-2.5">
              <div className="space-y-2">
                <div className="rounded-lg border border-white/5 bg-black/40 p-1.5">
                  <div className="text-[8px] uppercase tracking-wider text-zinc-500">
                    Execution Mode
                  </div>
                  <div className="mt-0.5 text-[10px] font-semibold text-champagne">
                    Fixed Expiry
                  </div>
                </div>
                <div className="rounded-lg border border-white/5 bg-black/40 p-1.5">
                  <div className="text-[8px] uppercase tracking-wider text-zinc-500">
                    Analysis
                  </div>
                  <div className="mt-0.5 text-[10px] font-semibold text-white">
                    Indicators + Draw
                  </div>
                </div>
              </div>

              <div className="mt-2 space-y-1.5">
                <div className="flex items-center justify-center gap-1 rounded-lg bg-emerald-500/90 py-1.5 text-[10px] font-bold text-black">
                  <ArrowUpRight className="h-3 w-3" />
                  CALL
                </div>
                <div className="flex items-center justify-center gap-1 rounded-lg bg-rose-500/90 py-1.5 text-[10px] font-bold text-white">
                  <ArrowDownRight className="h-3 w-3" />
                  PUT
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Laptop metallic base */}
        <div className="relative mx-auto h-4 w-full rounded-b-xl border-x border-b border-gold/35 bg-gradient-to-b from-[#302c25] via-[#181714] to-[#0a0a0b] shadow-[0_12px_35px_rgba(212,175,55,0.22)]">
          <div className="mx-auto h-1 w-16 rounded-b-md bg-gold/40" />
        </div>
      </FloatingElements>
    </div>
  );
}
