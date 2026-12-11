import { motion, useReducedMotion } from "framer-motion";
import { ChevronDown, ChevronRight, Info, RefreshCw, Sparkles, X } from "lucide-react";
import { useCallback, useEffect, useState } from "react";
import type { CandleItem } from "../../../services/marketService";
import type { Asset } from "../../../types/market";
import {
  chartAnalysisService,
  type MarketIntelligenceResponse,
} from "../services/chartAnalysisService";
import type { IndicatorCalculationResult } from "../utils/indicatorEngine";
import { PLANNED_INDICATORS } from "../utils/indicators";

export interface IntelligenceLayerToggles {
  sr: boolean;
  fvg: boolean;
  ob: boolean;
  liquidity: boolean;
}

interface AiChartAnalysisModalProps {
  open: boolean;
  onClose: () => void;
  asset: Asset | null;
  timeframe: string;
  candles: CandleItem[];
  overlayResults: IndicatorCalculationResult[];
  oscillatorResults: IndicatorCalculationResult[];
  layers?: IntelligenceLayerToggles;
  onToggleLayer?: (layer: keyof IntelligenceLayerToggles) => void;
  onAnalysisLoaded?: (data: MarketIntelligenceResponse | null) => void;
}

export function AiChartAnalysisModal({
  open,
  onClose,
  asset,
  timeframe,
  candles,
  overlayResults,
  oscillatorResults,
  layers = { sr: true, fvg: true, ob: true, liquidity: true },
  onToggleLayer,
  onAnalysisLoaded,
}: AiChartAnalysisModalProps) {
  const prefersReducedMotion = useReducedMotion();
  const [analysis, setAnalysis] = useState<MarketIntelligenceResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [autoAnalyze, setAutoAnalyze] = useState(true);
  const [expanded, setExpanded] = useState<Record<string, boolean>>({
    overview: true,
    trends: true,
    smc: true,
    ict: true,
    volatility: false,
    sr: false,
    mtf: true,
    indicators: false,
  });

  const runAnalysis = useCallback(async () => {
    if (!asset) return;
    setLoading(true);
    setError(null);
    try {
      const res = await chartAnalysisService.getMarketIntelligence(
        asset.id,
        asset.market_type,
        timeframe,
        120
      );
      setAnalysis(res);
      onAnalysisLoaded?.(res);
    } catch {
      setError("Unable to load market intelligence from backend.");
    } finally {
      setLoading(false);
    }
  }, [asset, timeframe, onAnalysisLoaded]);

  useEffect(() => {
    if (open && autoAnalyze && asset) {
      void runAnalysis();
    }
  }, [open, autoAnalyze, asset?.id, asset?.market_type, timeframe, runAnalysis]);

  if (!open) return null;

  const latestCandle = candles.length > 0 ? candles[candles.length - 1] : null;
  const precision = asset?.price_precision ?? 5;
  const activeResults = [...overlayResults, ...oscillatorResults];

  const toggleSec = (k: string) =>
    setExpanded((prev) => ({ ...prev, [k]: !prev[k] }));

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label="AI Market Intelligence"
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4 backdrop-blur-sm"
    >
      <motion.div
        initial={prefersReducedMotion ? false : { opacity: 0, scale: 0.96, y: 8 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        transition={{ duration: 0.18 }}
        className="flex max-h-[88vh] w-full max-w-2xl flex-col rounded-2xl border border-gold/30 bg-[#101010] p-5 text-xs text-slate-200 shadow-2xl"
      >
        {/* Header */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#242424] pb-3">
          <div className="flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-champagne" />
            <div>
              <h2 className="text-sm font-semibold text-white">
                AI Market Intelligence
              </h2>
              <p className="text-[10px] text-zinc-400">
                {asset ? `${asset.symbol} · ${timeframe} · ${asset.market_type}` : "No asset selected"}
                {analysis ? ` · Analyzed ${new Date(analysis.analyzed_at).toLocaleTimeString()}` : ""}
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <label className="inline-flex cursor-pointer items-center gap-1.5 text-[11px] text-zinc-300">
              <input
                type="checkbox"
                checked={autoAnalyze}
                onChange={(e) => setAutoAnalyze(e.target.checked)}
                className="accent-gold"
              />
              <span>Auto</span>
            </label>
            <button
              type="button"
              onClick={() => void runAnalysis()}
              disabled={loading || !asset}
              className="inline-flex items-center gap-1 rounded-lg border border-gold/40 bg-gold/15 px-2.5 py-1 text-[11px] font-semibold text-champagne hover:bg-gold/25 disabled:opacity-50"
            >
              <RefreshCw className={`h-3 w-3 ${loading ? "animate-spin" : ""}`} />
              <span>{analysis ? "Refresh" : "Analyze Chart"}</span>
            </button>
            <button
              type="button"
              onClick={onClose}
              aria-label="Close AI Chart Analysis"
              className="rounded-lg p-1 text-zinc-400 hover:bg-[#1B1B1B] hover:text-white"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Chart Overlay Layer Toggles */}
        {onToggleLayer && (
          <div className="mt-3 flex flex-wrap items-center gap-1.5 border-b border-[#1E1E1E] pb-2.5">
            <span className="mr-1 text-[10px] font-semibold uppercase tracking-wider text-zinc-400">
              Chart Overlays:
            </span>
            {(
              [
                { key: "sr", label: "S/R Zones" },
                { key: "ob", label: "Order Blocks" },
                { key: "fvg", label: "FVG" },
                { key: "liquidity", label: "Liquidity / Eq" },
              ] as const
            ).map((item) => (
              <button
                key={item.key}
                type="button"
                onClick={() => onToggleLayer(item.key)}
                className={`rounded-md border px-2 py-0.5 text-[10px] font-semibold transition ${
                  layers[item.key]
                    ? "border-gold/50 bg-gold/15 text-champagne"
                    : "border-[#292929] bg-[#151515] text-zinc-400 hover:text-white"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>
        )}

        {/* Body */}
        <div className="mt-3 flex-1 space-y-2.5 overflow-y-auto pr-1">
          {error && (
            <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-2.5 text-amber-200">
              {error}
            </div>
          )}

          {analysis && (
            <>
              {/* Confidence & Data Integrity */}
              <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#292929] bg-[#151515] p-3">
                <div className="flex flex-wrap items-center gap-2">
                  <span
                    className={`rounded px-2 py-0.5 font-mono text-[10px] font-bold ${
                      analysis.confidence === "HIGH"
                        ? "bg-emerald-500/20 text-emerald-300"
                        : analysis.confidence === "MEDIUM"
                        ? "bg-gold/20 text-champagne"
                        : "bg-rose-500/20 text-rose-300"
                    }`}
                  >
                    CONFIDENCE: {analysis.confidence}
                  </span>
                  <span className="rounded bg-[#222228] px-2 py-0.5 font-mono text-[10px] text-zinc-300">
                    {analysis.candle_count} BARS ({analysis.market_type})
                  </span>
                  {analysis.is_stale && (
                    <span className="rounded bg-amber-500/20 px-2 py-0.5 font-mono text-[10px] text-amber-300">
                      STALE FEED
                    </span>
                  )}
                </div>
                {latestCandle && (
                  <span className="font-mono text-[11px] text-zinc-300">
                    Close: {Number(latestCandle.close).toFixed(precision)}
                  </span>
                )}
              </div>

              {analysis.missing_data.length > 0 && (
                <div className="rounded-xl border border-amber-500/25 bg-amber-500/10 p-2.5 text-[11px] text-amber-200">
                  <strong>Data Limitations:</strong> {analysis.missing_data.join(" ")}
                </div>
              )}

              {/* Market Overview & Overall Bias */}
              <Section
                title="1. Market Overview & Overall Bias"
                open={expanded.overview}
                onToggle={() => toggleSec("overview")}
              >
                <p className="text-zinc-200">{analysis.explanation.market_overview}</p>
                <p className="mt-1.5 font-semibold text-champagne">
                  Bias: {analysis.explanation.overall_bias}
                </p>
                <p className="mt-1 text-[11px] text-zinc-400">
                  Condition: {analysis.market_condition.condition} · {analysis.explanation.why}
                </p>
              </Section>

              {/* Major & Minor Trend */}
              <Section
                title="2. Major & Minor Trend"
                open={expanded.trends}
                onToggle={() => toggleSec("trends")}
              >
                <div className="grid gap-2 sm:grid-cols-2">
                  <div className="rounded-lg border border-[#292929] bg-[#121212] p-2.5">
                    <p className="text-[10px] uppercase text-zinc-400">
                      Major Trend ({analysis.htf_timeframe})
                    </p>
                    <p className="mt-0.5 font-semibold text-white">
                      {analysis.major_trend.classification} ({analysis.major_trend.strength}%)
                    </p>
                    <p className="mt-1 font-mono text-[10px] text-zinc-400">
                      HH:{analysis.major_trend.hh_count} HL:{analysis.major_trend.hl_count} LH:
                      {analysis.major_trend.lh_count} LL:{analysis.major_trend.ll_count}
                    </p>
                  </div>
                  <div className="rounded-lg border border-[#292929] bg-[#121212] p-2.5">
                    <p className="text-[10px] uppercase text-zinc-400">
                      Minor Trend ({analysis.timeframe})
                    </p>
                    <p className="mt-0.5 font-semibold text-white">
                      {analysis.minor_trend.classification}
                    </p>
                    {analysis.conflicting_signals.length > 0 && (
                      <p className="mt-1 text-[10px] text-amber-300">
                        {analysis.conflicting_signals[0]}
                      </p>
                    )}
                  </div>
                </div>
              </Section>

              {/* Market Structure & Liquidity */}
              <Section
                title="3. Market Structure & Liquidity"
                open={expanded.smc}
                onToggle={() => toggleSec("smc")}
              >
                <p className="text-zinc-300">{analysis.explanation.market_structure}</p>
                <p className="mt-1 text-[11px] text-zinc-400">{analysis.explanation.smc_analysis}</p>
                {analysis.smc.structure_events.length > 0 && (
                  <div className="mt-2 space-y-1">
                    {analysis.smc.structure_events.slice(-3).map((ev, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between rounded border border-[#242424] bg-[#121212] px-2 py-1 font-mono text-[10px]"
                      >
                        <span className={ev.bias === "BULLISH" ? "text-emerald-400" : "text-rose-400"}>
                          {ev.type} ({ev.bias})
                        </span>
                        <span>
                          {ev.price_level.toFixed(precision)} · {ev.confirmation_status}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </Section>

              {/* Imbalance Zones, Price Blocks & Dealing Range */}
              <Section
                title="4. Imbalance Zones, Price Blocks & Range"
                open={expanded.ict}
                onToggle={() => toggleSec("ict")}
              >
                <p className="text-zinc-300">{analysis.explanation.ict_analysis}</p>
                {analysis.ict.premium_discount && (
                  <div className="mt-2 rounded border border-[#242424] bg-[#121212] p-2 font-mono text-[10px]">
                    Range: {analysis.ict.premium_discount.range_low.toFixed(precision)} –{" "}
                    {analysis.ict.premium_discount.range_high.toFixed(precision)} · Eq (50%):{" "}
                    {analysis.ict.premium_discount.equilibrium.toFixed(precision)} · Zone:{" "}
                    <span className="text-champagne">{analysis.ict.premium_discount.current_zone}</span>
                  </div>
                )}
              </Section>

              {/* Volatility */}
              <Section
                title="5. Market Volatility Intelligence"
                open={expanded.volatility}
                onToggle={() => toggleSec("volatility")}
              >
                <p className="text-zinc-300">{analysis.explanation.volatility}</p>
                <p className="mt-1 font-mono text-[10px] text-zinc-400">
                  Avg Body: {analysis.volatility.avg_body} · Wick/Body Ratio:{" "}
                  {analysis.volatility.wick_to_body_ratio}
                </p>
              </Section>

              {/* Support & Resistance */}
              <Section
                title="6. Support & Resistance Zones"
                open={expanded.sr}
                onToggle={() => toggleSec("sr")}
              >
                {analysis.support_resistance.length === 0 ? (
                  <p className="text-zinc-400">No distinct S/R clusters detected.</p>
                ) : (
                  <div className="space-y-1">
                    {analysis.support_resistance.map((z, i) => (
                      <div
                        key={i}
                        className="flex items-center justify-between rounded border border-[#242424] bg-[#121212] px-2 py-1 font-mono text-[10px]"
                      >
                        <span className={z.zone_type === "SUPPORT" ? "text-emerald-400" : "text-rose-400"}>
                          {z.zone_type} ({z.strength})
                        </span>
                        <span>
                          {z.low.toFixed(precision)}–{z.high.toFixed(precision)} · {z.reactions}x ·{" "}
                          {z.price_relation}
                        </span>
                      </div>
                    ))}
                  </div>
                )}
              </Section>

              {/* Multi-Timeframe */}
              <Section
                title="7. Multi-Timeframe Confluence"
                open={expanded.mtf}
                onToggle={() => toggleSec("mtf")}
              >
                <div className="grid grid-cols-2 gap-1.5 sm:grid-cols-4">
                  {analysis.multi_timeframe.map((m) => (
                    <div
                      key={m.timeframe}
                      className="rounded border border-[#242424] bg-[#121212] p-2 text-center"
                    >
                      <p className="font-mono text-[10px] font-bold text-champagne">{m.timeframe}</p>
                      <p className="mt-0.5 text-[10px] text-zinc-200">{m.classification}</p>
                    </div>
                  ))}
                </div>
              </Section>
            </>
          )}

          {/* Active Indicator Readings */}
          <Section
            title="8. Active Indicator Readings"
            open={expanded.indicators}
            onToggle={() => toggleSec("indicators")}
          >
            {activeResults.length === 0 ? (
              <p className="text-zinc-400">
                No indicators active. Add indicators from the chart toolbar to view live computed values.
              </p>
            ) : (
              <div className="space-y-1.5">
                {activeResults.map((res, idx) => {
                  const def = PLANNED_INDICATORS.find((d) => d.id === res.indicatorId);
                  const latestSeries = res.series
                    .map((s) => {
                      const pt = s.points[s.points.length - 1];
                      return pt ? `${s.label}: ${pt.value.toFixed(4)}` : null;
                    })
                    .filter(Boolean);
                  return (
                    <div
                      key={`${res.indicatorId}-${idx}`}
                      className="rounded border border-[#242424] bg-[#121212] p-2"
                    >
                      <p className="font-semibold text-white">
                        {def?.name ?? res.indicatorId.toUpperCase()}
                      </p>
                      <p className="mt-0.5 font-mono text-[10px] text-champagne">
                        {res.volumeUnavailable
                          ? "Volume unavailable"
                          : res.insufficientData
                          ? "Insufficient candles"
                          : latestSeries.join(" · ") || "Computed"}
                      </p>
                    </div>
                  );
                })}
              </div>
            )}
          </Section>

          <div className="flex items-start gap-2 rounded-xl border border-amber-500/25 bg-amber-500/10 p-2.5 text-[11px] text-amber-200">
            <Info className="mt-0.5 h-3.5 w-3.5 shrink-0" />
            <span>
              Educational market structure explanation derived strictly from loaded OHLC data. Does not guarantee market direction or automatically execute trades.
            </span>
          </div>
        </div>
      </motion.div>
    </div>
  );
}

function Section({
  title,
  open,
  onToggle,
  children,
}: {
  title: string;
  open: boolean;
  onToggle: () => void;
  children: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-[#242424] bg-[#141414]">
      <button
        type="button"
        onClick={onToggle}
        className="flex w-full items-center justify-between px-3 py-2 text-left text-[11px] font-semibold text-white hover:text-champagne"
      >
        <span>{title}</span>
        {open ? <ChevronDown className="h-3.5 w-3.5" /> : <ChevronRight className="h-3.5 w-3.5" />}
      </button>
      {open && <div className="border-t border-[#1F1F1F] px-3 py-2.5">{children}</div>}
    </div>
  );
}
