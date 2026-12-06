import { useQuery } from "@tanstack/react-query";
import { motion, useReducedMotion } from "framer-motion";
import { marketService } from "../../services/marketService";

const HERO_CANDLES = [
  { x: 14, o: 126, c: 118, h: 114, l: 132, v: 12, up: true },
  { x: 26, o: 118, c: 122, h: 115, l: 127, v: 10, up: false },
  { x: 38, o: 122, c: 110, h: 106, l: 126, v: 15, up: true },
  { x: 50, o: 110, c: 102, h: 98, l: 115, v: 18, up: true },
  { x: 62, o: 102, c: 109, h: 99, l: 114, v: 13, up: false },
  { x: 74, o: 109, c: 96, h: 91, l: 113, v: 19, up: true },
  { x: 86, o: 96, c: 88, h: 82, l: 100, v: 22, up: true },
  { x: 98, o: 88, c: 95, h: 85, l: 101, v: 14, up: false },
  { x: 110, o: 95, c: 104, h: 92, l: 109, v: 16, up: false },
  { x: 122, o: 104, c: 90, h: 86, l: 107, v: 20, up: true },
  { x: 134, o: 90, c: 76, h: 70, l: 94, v: 25, up: true },
  { x: 146, o: 76, c: 64, h: 58, l: 80, v: 28, up: true },
  { x: 158, o: 64, c: 74, h: 61, l: 79, v: 18, up: false },
  { x: 170, o: 74, c: 84, h: 70, l: 89, v: 19, up: false },
  { x: 182, o: 84, c: 70, h: 65, l: 88, v: 21, up: true },
  { x: 194, o: 70, c: 58, h: 53, l: 74, v: 24, up: true },
  { x: 206, o: 58, c: 50, h: 44, l: 63, v: 26, up: true },
  { x: 218, o: 50, c: 57, h: 47, l: 62, v: 17, up: false },
  { x: 230, o: 57, c: 42, h: 36, l: 60, v: 29, up: true },
  { x: 242, o: 42, c: 34, h: 28, l: 46, v: 32, up: true },
  { x: 254, o: 34, c: 28, h: 22, l: 39, v: 27, up: true },
];

export function TradingChartPreview() {
  const prefersReducedMotion = useReducedMotion();

  const assetsQuery = useQuery({
    queryKey: ["landing-preview-assets"],
    queryFn: () => marketService.listAssets({ category: "CRYPTO", search: "BTC" }),
    retry: false,
    staleTime: 60000,
  });

  const btcAsset = assetsQuery.data?.items?.[0] ?? null;

  const quoteQuery = useQuery({
    queryKey: ["landing-preview-quote", btcAsset?.id],
    queryFn: () => marketService.getAssetQuote(btcAsset!.id, "LIVE"),
    enabled: btcAsset !== null,
    retry: false,
    staleTime: 15000,
  });

  const livePrice = quoteQuery.data?.price
    ? Number(quoteQuery.data.price).toLocaleString(undefined, {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2,
      })
    : "68,432.17";

  return (
    <motion.div
      initial={prefersReducedMotion ? false : { opacity: 0, x: 36 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.85, delay: 0.25, ease: [0.22, 1, 0.36, 1] }}
      className="relative mx-auto w-full max-w-[460px] [perspective:1200px]"
    >
      {/* Golden base ambient glow */}
      <div
        aria-hidden="true"
        className="pointer-events-none absolute -bottom-4 left-6 right-6 h-10 rounded-full bg-gold/25 blur-2xl"
      />

      <div className="relative overflow-hidden rounded-2xl border border-white/15 bg-gradient-to-b from-[#131417] to-[#08090b] p-4 shadow-[0_28px_80px_rgba(0,0,0,0.9)] lg:[transform:rotateY(-11deg)_rotateX(3deg)]">
        {/* Top bar */}
        <div className="flex items-start justify-between border-b border-white/10 pb-3">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-full bg-[#F7931A] text-sm font-bold text-white shadow-[0_0_16px_rgba(247,147,26,0.45)]">
              ₿
            </span>
            <div>
              <p className="text-sm font-bold tracking-tight text-white">
                {btcAsset?.symbol ?? "BTC/USDT"}
              </p>
              <p className="text-[11px] text-zinc-400">Bitcoin</p>
            </div>
          </div>

          <div className="text-right">
            <p className="text-xs font-semibold text-[#22C55E]">+2.85%</p>
            <p className="font-mono text-base font-bold text-white">${livePrice}</p>
          </div>
        </div>

        {/* Candlestick chart + price scale */}
        <div className="relative mt-3 rounded-xl bg-[#07080a]/90 p-2.5">
          <svg
            viewBox="0 0 320 165"
            className="h-44 w-full sm:h-48"
            role="img"
            aria-label="BTC/USDT real-time candlestick chart preview"
          >
            {/* Grid lines */}
            {[26, 56, 86, 116, 144].map((y) => (
              <line
                key={y}
                x1="8"
                y1={y}
                x2="268"
                y2={y}
                stroke="rgba(255,255,255,0.06)"
                strokeWidth="1"
              />
            ))}

            {/* Right axis labels */}
            <text x="274" y="29" fill="#9CA3AF" fontSize="9" fontFamily="monospace">
              70,000
            </text>
            <rect x="272" y="45" width="46" height="14" rx="3" fill="#16A34A" />
            <text
              x="275"
              y="55"
              fill="#FFFFFF"
              fontSize="8.5"
              fontWeight="bold"
              fontFamily="monospace"
            >
              {livePrice}
            </text>
            <text x="274" y="89" fill="#9CA3AF" fontSize="9" fontFamily="monospace">
              66,000
            </text>
            <text x="274" y="119" fill="#9CA3AF" fontSize="9" fontFamily="monospace">
              64,000
            </text>
            <text x="274" y="147" fill="#9CA3AF" fontSize="9" fontFamily="monospace">
              62,000
            </text>

            {/* Candlesticks + volume bars */}
            {HERO_CANDLES.map((c) => {
              const color = c.up ? "#22C55E" : "#EF4444";
              const top = Math.min(c.o, c.c);
              const height = Math.max(Math.abs(c.c - c.o), 4);
              return (
                <g key={c.x}>
                  {/* Volume bar at bottom */}
                  <rect
                    x={c.x - 3}
                    y={160 - c.v}
                    width="6"
                    height={c.v}
                    rx="1"
                    fill={color}
                    opacity="0.28"
                  />
                  {/* Wick */}
                  <line
                    x1={c.x}
                    y1={c.h}
                    x2={c.x}
                    y2={c.l}
                    stroke={color}
                    strokeWidth="1.4"
                  />
                  {/* Body */}
                  <rect
                    x={c.x - 3.5}
                    y={top}
                    width="7"
                    height={height}
                    rx="1"
                    fill={color}
                  />
                </g>
              );
            })}
          </svg>
        </div>

        {/* Subtle golden bottom reflection strip */}
        <div className="mt-2 h-0.5 w-full bg-gradient-to-r from-transparent via-gold/60 to-transparent" />
      </div>
    </motion.div>
  );
}
