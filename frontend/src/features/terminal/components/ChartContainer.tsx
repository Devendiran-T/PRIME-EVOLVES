import {
  Activity,
  AlertTriangle,
  CandlestickChart,
  Eye,
  EyeOff,
  PenTool,
  Plus,
  Sparkles,
  WifiOff,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { useQuery } from "@tanstack/react-query";
import { Suspense, lazy, memo, useEffect, useMemo, useRef, useState } from "react";
import { LoadingSpinner } from "../../../components/common/LoadingSpinner";
import { StatusBadge } from "../../../components/common/StatusBadge";
import { tradeService } from "../../../services/tradeService";
import type { Asset } from "../../../types/market";
import {
  useMarketWebSocket,
  type LiveQuoteMessage,
} from "../hooks/useMarketWebSocket";
import { useAssetCandles, useAssetQuote } from "../hooks/useTerminalData";
import {
  chartAnalysisService,
  type ChartDrawingData,
  type MarketIntelligenceResponse,
} from "../services/chartAnalysisService";
import type { IntelligenceLayerToggles } from "./AiChartAnalysisModal";
import {
  useChartAnalysisStore,
  type ChartDrawingItem,
} from "../stores/useChartAnalysisStore";
import { useTerminalStore } from "../stores/useTerminalStore";
import type { MarketConnectionStatus } from "../types/terminal";
import {
  computeIndicator,
  hasValidVolume,
  type IndicatorSettings,
  type OHLCVCandle,
} from "../utils/indicatorEngine";
import { ChartToolbar } from "./ChartToolbar";
import { DrawingOverlay } from "./DrawingOverlay";
import { DrawingToolbar } from "./DrawingToolbar";
import { IndicatorPanel } from "./IndicatorPanel";
import {
  LightweightChartCanvas,
  type AnalysisPriceOverlay,
  type HoverCandleReadout,
} from "./LightweightChartCanvas";
import { MarketStatus } from "./MarketStatus";
import { OscillatorPane } from "./OscillatorPane";
import type { NumericCandle } from "../utils/heikinAshi";

const ChartTemplatesModal = lazy(() =>
  import("./ChartTemplatesModal").then((m) => ({ default: m.ChartTemplatesModal }))
);
const IndicatorSettingsModal = lazy(() =>
  import("./IndicatorSettingsModal").then((m) => ({
    default: m.IndicatorSettingsModal,
  }))
);
const AiChartAnalysisModal = lazy(() =>
  import("./AiChartAnalysisModal").then((m) => ({
    default: m.AiChartAnalysisModal,
  }))
);

interface ChartContainerProps {
  asset: Asset | null;
  isLoading: boolean;
  connectionStatus: MarketConnectionStatus;
  onOpenPairSelector?: () => void;
  hideTopBars?: boolean;
}

const CHART_TIMEFRAME_GRID = [
  "5s", "10s", "15s", "30s",
  "1m", "2m", "3m", "5m",
  "10m", "15m", "30m", "1h",
  "4h", "1d",
];

function timeframeToSeconds(tf: string): number {
  const num = parseInt(tf, 10) || 1;
  if (tf.endsWith("s")) return num;
  if (tf.endsWith("m")) return num * 60;
  if (tf.endsWith("h")) return num * 3600;
  if (tf.endsWith("d")) return num * 86400;
  return 60;
}

const CandleCountdownPill = memo(function CandleCountdownPill({
  timeframe,
}: {
  timeframe: string;
}) {
  const [remainingSec, setRemainingSec] = useState(60);

  useEffect(() => {
    const tfSec = timeframeToSeconds(timeframe);
    const computeRemaining = () => {
      const nowSec = Math.floor(Date.now() / 1000);
      return tfSec - (nowSec % tfSec);
    };
    setRemainingSec(computeRemaining());
    const id = window.setInterval(() => {
      setRemainingSec(computeRemaining());
    }, 1000);
    return () => window.clearInterval(id);
  }, [timeframe]);

  return (
    <span className="text-white">
      {String(Math.floor(remainingSec / 60)).padStart(2, "0")}:
      {String(remainingSec % 60).padStart(2, "0")}
    </span>
  );
});

const LiveClockPill = memo(function LiveClockPill({
  timezone,
}: {
  timezone: string;
}) {
  const [timeText, setTimeText] = useState("");

  useEffect(() => {
    const formatNow = () => {
      try {
        const opts: Intl.DateTimeFormatOptions = {
          hour: "2-digit",
          minute: "2-digit",
          second: "2-digit",
          hour12: false,
          ...(timezone && timezone !== "LOCAL" ? { timeZone: timezone } : {}),
        };
        return new Intl.DateTimeFormat("en-GB", opts).format(new Date());
      } catch {
        return new Date().toISOString().slice(11, 19);
      }
    };
    setTimeText(formatNow());
    const id = window.setInterval(() => setTimeText(formatNow()), 1000);
    return () => window.clearInterval(id);
  }, [timezone]);

  const tzLabel =
    timezone === "Asia/Kolkata"
      ? "IST"
      : timezone === "LOCAL"
      ? "LOCAL"
      : timezone;

  return (
    <span
      aria-label="Market clock"
      title={`Current time (${tzLabel})`}
      className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-[#2A2A31] bg-[#0E0E10]/90 px-2 py-1 font-mono text-[10px] font-semibold tabular-nums text-zinc-300 backdrop-blur-md"
    >
      <span className="text-white">{timeText}</span>
      <span className="text-[#9A978F]">{tzLabel}</span>
    </span>
  );
});

export function ChartContainer({
  asset,
  isLoading,
  connectionStatus,
  onOpenPairSelector,
  hideTopBars = false,
}: ChartContainerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [liveQuote, setLiveQuote] = useState<LiveQuoteMessage | null>(null);
  const [liveCandle, setLiveCandle] = useState<NumericCandle | null>(null);
  const [hoverReadout, setHoverReadout] = useState<HoverCandleReadout | null>(null);
  const [tfPopoverOpen, setTfPopoverOpen] = useState(false);
  const [chartTypePopoverOpen, setChartTypePopoverOpen] = useState(false);
  const [aiAnalysisOpen, setAiAnalysisOpen] = useState(false);
  const [intelligenceData, setIntelligenceData] =
    useState<MarketIntelligenceResponse | null>(null);
  const [intelligenceLayers, setIntelligenceLayers] =
    useState<IntelligenceLayerToggles>({
      sr: true,
      fvg: true,
      ob: true,
      liquidity: true,
    });

  const analysisOverlays = useMemo<AnalysisPriceOverlay[]>(() => {
    if (!intelligenceData) return [];
    const out: AnalysisPriceOverlay[] = [];
    if (intelligenceLayers.sr) {
      for (const z of intelligenceData.support_resistance.slice(0, 4)) {
        out.push({
          price: z.mid,
          color: z.zone_type === "SUPPORT" ? "#20C997" : "#F05D5E",
          title: `${z.zone_type === "SUPPORT" ? "SUP" : "RES"} (${z.reactions}x)`,
          lineStyle: "dashed",
        });
      }
    }
    if (intelligenceLayers.ob) {
      for (const ob of intelligenceData.ict.order_blocks.slice(0, 2)) {
        out.push({
          price: (ob.low + ob.high) / 2,
          color: ob.type === "BULLISH_OB" ? "#34d399" : "#fb7185",
          title: ob.type === "BULLISH_OB" ? "Bull OB" : "Bear OB",
          lineStyle: "dotted",
        });
      }
    }
    if (intelligenceLayers.fvg) {
      for (const fvg of intelligenceData.ict.fair_value_gaps.slice(0, 2)) {
        out.push({
          price: (fvg.low + fvg.high) / 2,
          color: fvg.type === "BULLISH_FVG" ? "#38bdf8" : "#f59e0b",
          title: fvg.type === "BULLISH_FVG" ? "Bull FVG" : "Bear FVG",
          lineStyle: "dotted",
        });
      }
    }
    if (intelligenceLayers.liquidity && intelligenceData.ict.premium_discount) {
      out.push({
        price: intelligenceData.ict.premium_discount.equilibrium,
        color: "#D6A94F",
        title: "Eq 50%",
        lineStyle: "dashed",
      });
    }
    return out;
  }, [intelligenceData, intelligenceLayers]);
  const {
    timeframe,
    setTimeframe,
    chartType,
    setChartType,
    openAssetTabs,
    switchAssetTab,
    closeAssetTab,
    zoomLevel,
    chartResetNonce,
    chartPreferences,
    crosshairEnabled,
    isFullscreen,
    setFullscreen,
    setIndicatorPanelOpen,
    setDrawingToolbarOpen,
    drawingToolbarOpen,
    indicatorPanelOpen,
    zoomIn,
    zoomOut,
  } = useTerminalStore();

  const {
    activeIndicators,
    setActiveIndicators,
    toggleIndicatorVisibility,
    removeActiveIndicator,
    setEditingIndicatorId,
    setDrawings,
  } = useChartAnalysisStore();

  useEffect(() => {
    setLiveQuote(null);
    setLiveCandle(null);
    setHoverReadout(null);
    setIntelligenceData(null);
  }, [asset?.id, asset?.market_type, timeframe]);

  const quoteQuery = useAssetQuote(asset?.id ?? null, asset?.market_type);
  const candlesQuery = useAssetCandles(
    asset?.id ?? null,
    timeframe,
    asset?.market_type
  );
  const openTradesQuery = useQuery({
    queryKey: ["open-trades"],
    queryFn: () => tradeService.listOpenTrades(),
    staleTime: 4000,
    retry: false,
    enabled: Boolean(asset),
  });

  const tradeMarkers = useMemo(() => {
    if (!asset) return [];
    const items = openTradesQuery.data?.items ?? [];
    return items
      .filter(
        (t) =>
          t.asset_id === asset.id &&
          t.market_type === asset.market_type &&
          ["ACCEPTED", "OPEN", "SETTLING", "WON", "LOST", "REFUNDED"].includes(t.status)
      )
      .map((t) => ({
        time: Math.floor(new Date(t.entry_timestamp).getTime() / 1000),
        direction: t.direction,
        label: `${t.direction} @ ${t.entry_price}`,
      }));
  }, [asset, openTradesQuery.data]);

  const { wsState } = useMarketWebSocket(
    asset?.id ?? null,
    asset?.market_type,
    timeframe,
    {
      onQuote: (q) => {
        if (q.asset_id !== asset?.id || q.market_type !== asset?.market_type) return;
        setLiveQuote(q);
      },
      onCandle: (c) => {
        if (c.asset_id !== asset?.id || c.market_type !== asset?.market_type) return;
        const unix = Math.floor(new Date(c.timestamp).getTime() / 1000);
        if (!Number.isFinite(unix)) return;
        setLiveCandle({
          time: unix,
          open: Number(c.open),
          high: Number(c.high),
          low: Number(c.low),
          close: Number(c.close),
        });
      },
    }
  );

  // Load persisted indicator configs & drawings isolated by (asset, market_type, timeframe)
  useEffect(() => {
    if (!asset) return;
    let active = true;
    chartAnalysisService
      .listIndicatorConfigs(asset.id, asset.market_type, timeframe)
      .then((configs) => {
        if (!active) return;
        setActiveIndicators(
          configs.map((c) => ({
            id: c.indicator_name,
            backendId: c.id,
            settings: c.configuration_json,
            visibility: c.visibility,
          }))
        );
      })
      .catch(() => {});

    chartAnalysisService
      .listDrawings(asset.id, asset.market_type, timeframe)
      .then((items) => {
        if (!active) return;
        setDrawings(
          items.map((d) => ({
            localId: `srv-${d.id}`,
            backendId: d.id,
            drawingType: d.drawing_type,
            data: d.drawing_data_json,
          }))
        );
      })
      .catch(() => {});

    return () => {
      active = false;
    };
  }, [asset, timeframe, setActiveIndicators, setDrawings]);

  const candles = candlesQuery.data?.candles ?? [];

  const ohlcvCandles: OHLCVCandle[] = useMemo(
    () =>
      candles
        .map((c) => ({
          time: Math.floor(new Date(c.time).getTime() / 1000),
          open: Number(c.open),
          high: Number(c.high),
          low: Number(c.low),
          close: Number(c.close),
          volume: c.volume !== null ? Number(c.volume) : null,
        }))
        .filter((c) => Number.isFinite(c.time) && Number.isFinite(c.close))
        .sort((a, b) => a.time - b.time),
    [candles]
  );

  const volumeAvailable = useMemo(
    () => ohlcvCandles.length === 0 || hasValidVolume(ohlcvCandles),
    [ohlcvCandles]
  );

  const priceContext = useMemo(() => {
    if (ohlcvCandles.length === 0) return undefined;
    let minPrice = Infinity;
    let maxPrice = -Infinity;
    for (const c of ohlcvCandles) {
      if (c.low < minPrice) minPrice = c.low;
      if (c.high > maxPrice) maxPrice = c.high;
    }
    return {
      minPrice,
      maxPrice,
      minTime: ohlcvCandles[0].time,
      maxTime: ohlcvCandles[ohlcvCandles.length - 1].time,
      candleCount: ohlcvCandles.length,
      precision: asset?.price_precision ?? 2,
    };
  }, [ohlcvCandles, asset?.price_precision]);

  const calculatedIndicators = useMemo(
    () =>
      activeIndicators
        .filter((i) => i.visibility)
        .map((i) => computeIndicator(i.id, ohlcvCandles, i.settings)),
    [activeIndicators, ohlcvCandles]
  );

  const overlayResults = useMemo(
    () => calculatedIndicators.filter((r) => r.placement === "overlay"),
    [calculatedIndicators]
  );

  const paneIndicators = useMemo(
    () =>
      activeIndicators
        .filter((i) => i.visibility)
        .map((instance) => ({
          instance,
          result: computeIndicator(instance.id, ohlcvCandles, instance.settings),
        }))
        .filter((entry) => entry.result.placement === "pane"),
    [activeIndicators, ohlcvCandles]
  );

  const handleToggleFullscreen = () => {
    const next = !isFullscreen;
    setFullscreen(next);
    if (next && containerRef.current?.requestFullscreen) {
      containerRef.current.requestFullscreen().catch(() => {});
    } else if (!next && document.fullscreenElement && document.exitFullscreen) {
      document.exitFullscreen().catch(() => {});
    }
  };

  const handlePersistAddIndicator = (
    indicatorId: string,
    settings: IndicatorSettings
  ) => {
    if (!asset) return;
    chartAnalysisService
      .saveIndicatorConfig({
        asset_id: asset.id,
        market_type: asset.market_type,
        timeframe,
        indicator_name: indicatorId,
        configuration_json: settings,
        visibility: true,
      })
      .catch(() => {});
  };

  const handlePersistRemoveIndicator = (targetKey: string) => {
    const match = activeIndicators.find(
      (i) => (i.instanceId ?? i.id) === targetKey || i.id === targetKey
    );
    if (match?.backendId) {
      chartAnalysisService.deleteIndicatorConfig(match.backendId).catch(() => {});
    }
  };

  const handlePersistCreateDrawing = (
    drawingType: string,
    data: ChartDrawingData
  ) => {
    if (!asset) return;
    chartAnalysisService
      .createDrawing({
        asset_id: asset.id,
        market_type: asset.market_type,
        timeframe,
        drawing_type: drawingType,
        drawing_data_json: data,
      })
      .catch(() => {});
  };

  const handlePersistUpdateDrawing = (item: ChartDrawingItem) => {
    if (item.backendId) {
      chartAnalysisService.updateDrawing(item.backendId, item.data).catch(() => {});
    }
  };

  const handlePersistDeleteDrawing = (item: ChartDrawingItem) => {
    if (item.backendId) {
      chartAnalysisService.deleteDrawing(item.backendId).catch(() => {});
    }
  };

  const handleClearDrawings = () => {
    if (!asset) return;
    chartAnalysisService
      .clearDrawings(asset.id, asset.market_type, timeframe)
      .catch(() => {});
  };

  const quote = quoteQuery.data;
  const activePriceStr = liveQuote?.price ?? quote?.price ?? null;
  const activeTimestamp = liveQuote?.timestamp ?? quote?.timestamp ?? null;
  const activeProvider = liveQuote?.provider ?? quote?.provider ?? null;
  const activeStale = liveQuote?.is_stale ?? quote?.is_stale ?? false;

  const priceMetrics = useMemo(() => {
    if (!activePriceStr) return null;
    const current = Number(activePriceStr);
    const refCandle = ohlcvCandles[0];
    if (!Number.isFinite(current) || !refCandle || refCandle.open <= 0) {
      return { current, delta: null as number | null, pct: null as number | null };
    }
    const delta = current - refCandle.open;
    const pct = (delta / refCandle.open) * 100;
    return { current, delta, pct };
  }, [activePriceStr, ohlcvCandles]);

  const effectiveStatus: MarketConnectionStatus =
    activeStale || wsState === "stale"
      ? "stale"
      : liveQuote?.status === "CONNECTED" || quote?.status === "CONNECTED" || wsState === "connected"
      ? "connected"
      : quote?.status === "DELAYED" || wsState === "delayed"
      ? "delayed"
      : quote?.status === "UNAVAILABLE" || wsState === "unavailable"
      ? "unavailable"
      : connectionStatus;

  return (
    <div
      ref={containerRef}
      className="flex min-h-[380px] flex-1 flex-col overflow-hidden bg-[#050505]"
    >
      {/* Chart Header (rendered only when standalone / legacy bars enabled) */}
      {!hideTopBars && (
        <div className="flex h-9 shrink-0 items-center justify-between gap-2 overflow-x-auto whitespace-nowrap border-b border-[#292929] bg-[#0B0B0B] px-3">
          <div className="flex shrink-0 items-center gap-2">
            {asset ? (
              <>
                <span className="font-mono text-sm font-bold text-white">
                  {asset.symbol}
                </span>
                <span className="text-xs text-slate-400">
                  {asset.display_name}
                </span>
                <StatusBadge
                  label={asset.market_type}
                  variant={asset.market_type === "LIVE" ? "success" : "warning"}
                />
                {!asset.is_tradable && (
                  <StatusBadge label="UNAVAILABLE" variant="danger" />
                )}
              </>
            ) : (
              <span className="text-xs text-slate-400">
                Select an instrument from the market panel
              </span>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-3 text-[11px]">
            <span className="font-mono font-semibold text-white">
              {priceMetrics
                ? `Price: ${priceMetrics.current.toFixed(asset?.price_precision ?? 2)}`
                : "Price: — (No live feed)"}
            </span>
            {priceMetrics?.delta !== null && priceMetrics?.delta !== undefined && (
              <span
                className={`font-mono font-semibold ${
                  priceMetrics.delta >= 0 ? "text-emerald" : "text-crimson"
                }`}
              >
                {priceMetrics.delta >= 0 ? "+" : ""}
                {priceMetrics.delta.toFixed(asset?.price_precision ?? 2)} (
                {priceMetrics.pct! >= 0 ? "+" : ""}
                {priceMetrics.pct!.toFixed(2)}%)
              </span>
            )}
            {activeProvider && (
              <span className="font-mono text-[10px] text-slate-500">
                {activeProvider}
              </span>
            )}
            <MarketStatus status={effectiveStatus} />
            {activeTimestamp && (
              <span className="text-slate-500">
                Updated:{" "}
                {new Date(activeTimestamp).toLocaleTimeString(undefined, {
                  timeZone:
                    chartPreferences.displayTimezone &&
                    chartPreferences.displayTimezone !== "LOCAL"
                      ? chartPreferences.displayTimezone
                      : undefined,
                })}
              </span>
            )}
          </div>
        </div>
      )}

      {/* Stale data warning */}
      {effectiveStatus === "stale" && (
        <div
          role="alert"
          className="flex items-center gap-2 border-b border-amber-500/30 bg-amber-500/10 px-3 py-1.5 text-xs text-amber-300"
        >
          <AlertTriangle className="h-3.5 w-3.5 shrink-0" />
          <span>
            Stale quote warning: latest price is delayed or provider stopped
            updating.
          </span>
        </div>
      )}

      {/* Chart Toolbar (hidden in clean Quotex mode where bottom-left in-chart stack handles controls) */}
      {!hideTopBars && (
        <ChartToolbar
          supportedTimeframes={asset?.supported_timeframes ?? []}
          onToggleFullscreen={handleToggleFullscreen}
          onClearDrawings={handleClearDrawings}
        />
      )}

      {/* Chart Body + Drawing Toolbar */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        <DrawingToolbar />

        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
          <div className="relative flex min-h-[280px] flex-1 flex-col items-center justify-center">
            {/* Quotex-style vertical Buyers/Sellers sentiment bar with % */}
            <div
              aria-hidden="true"
              className="pointer-events-none absolute bottom-10 left-1.5 top-2 z-10 hidden flex-col items-center gap-1 sm:flex"
            >
              <span className="font-mono text-[9px] font-semibold text-[#2FBF8F]">58%</span>
              <div className="flex w-1 flex-1 flex-col overflow-hidden rounded-full bg-[#1C1C1C]">
                <div className="h-[58%] w-full bg-[#2FBF8F]" />
                <div className="h-[42%] w-full bg-[#E5604F]" />
              </div>
              <span className="font-mono text-[9px] font-semibold text-[#E5604F]">42%</span>
            </div>
            {isLoading || candlesQuery.isLoading ? (
              <LoadingSpinner label="Loading historical candles..." />
            ) : !asset ? (
              <p className="text-xs text-slate-400">
                Choose an instrument on the left to initialize the chart
                workspace.
              </p>
            ) : candles.length === 0 ? (
              <div className="max-w-md space-y-3 rounded-xl border border-dashed border-borderSubtle bg-surface/50 p-6 text-center">
                <div className="mx-auto flex h-10 w-10 items-center justify-center rounded-lg bg-elevated text-amber-400">
                  <WifiOff className="h-5 w-5" />
                </div>
                <p className="text-sm font-semibold text-white">
                  {asset.symbol} · {timeframe} · No Candle Data Available
                </p>
                <p className="text-xs text-slate-400">
                  {asset.market_type === "OTC" && !asset.is_tradable
                    ? "Authorized OTC data feed is not configured. Simulated prices are never fabricated."
                    : quote?.message ||
                      "Provider returned no historical candles or requires API credentials."}
                </p>
              </div>
            ) : (
              <LightweightChartCanvas
                candles={candles}
                liveCandle={liveCandle}
                chartType={chartType}
                crosshairEnabled={crosshairEnabled}
                zoomLevel={zoomLevel}
                resetNonce={chartResetNonce}
                preferences={chartPreferences}
                overlayResults={overlayResults}
                tradeMarkers={tradeMarkers}
                analysisOverlays={analysisOverlays}
                onHoverCandle={setHoverReadout}
              />
            )}

            {hoverReadout && (
              <div className="pointer-events-none absolute right-14 top-3 z-20 hidden rounded-lg border border-borderSubtle bg-[#0B0B0B]/90 px-2.5 py-1 font-mono text-[10px] text-slate-200 backdrop-blur-sm sm:flex sm:items-center sm:gap-2.5">
                <span className="text-textSecondary">{hoverReadout.timeText}</span>
                <span>O {hoverReadout.open.toFixed(asset?.price_precision ?? 2)}</span>
                <span className="text-emerald">H {hoverReadout.high.toFixed(asset?.price_precision ?? 2)}</span>
                <span className="text-crimson">L {hoverReadout.low.toFixed(asset?.price_precision ?? 2)}</span>
                <span>C {hoverReadout.close.toFixed(asset?.price_precision ?? 2)}</span>
              </div>
            )}

            <DrawingOverlay
              priceContext={priceContext}
              onCreateDrawing={handlePersistCreateDrawing}
              onUpdateDrawing={handlePersistUpdateDrawing}
              onDuplicateDrawing={(dup) =>
                handlePersistCreateDrawing(dup.drawingType, dup.data)
              }
              onDeleteDrawing={handlePersistDeleteDrawing}
            />

            {/* Floating Top-Left In-Chart Selected Pairs Bar (Quotex-style) */}
            <div className="pointer-events-auto absolute left-7 top-2.5 z-20 flex max-w-[calc(100%-5rem)] items-center gap-1.5 overflow-x-auto">
              {onOpenPairSelector && (
                <button
                  type="button"
                  onClick={onOpenPairSelector}
                  aria-label="Open trade pair selector"
                  title="Select trade pair"
                  className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-[#C9A24B] text-black shadow-lg transition hover:bg-[#E3C77E]"
                >
                  <Plus className="h-4 w-4 stroke-[2.5]" />
                </button>
              )}
              <span
                aria-label="Candle countdown"
                title="Time left until current candle closes (independent of trade expiry)"
                className="inline-flex shrink-0 items-center gap-1 rounded-lg border border-[#2A2A31] bg-[#0E0E10]/90 px-2 py-1 font-mono text-[10px] font-semibold tabular-nums text-[#9A978F] backdrop-blur-md"
              >
                <span>{timeframe}</span>
                <CandleCountdownPill timeframe={timeframe} />
              </span>
              <LiveClockPill timezone={chartPreferences.displayTimezone || "Asia/Kolkata"} />
              {openAssetTabs.map((tab) => {
                const isActive = asset?.id === tab.assetId;
                return (
                  <div
                    key={`inchart-${tab.assetId}-${tab.marketType}`}
                    className={`inline-flex shrink-0 items-center gap-1.5 rounded-lg border px-2.5 py-1 text-[11px] backdrop-blur-md transition ${
                      isActive
                        ? "border-[#C9A24B]/60 bg-[#0E0E10]/95 text-white shadow-lg"
                        : "border-[#2A2A31] bg-[#17171B]/85 text-zinc-400 hover:text-white"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => switchAssetTab(tab.assetId)}
                      className="inline-flex items-center gap-1.5"
                    >
                      <span className="font-mono font-bold">{tab.symbol}</span>
                      {tab.payoutPercentage && (
                        <span className="font-mono text-[10px] font-bold text-[#E3C77E]">
                          {Number(tab.payoutPercentage).toFixed(0)}%
                        </span>
                      )}
                    </button>
                    {openAssetTabs.length > 1 && (
                      <button
                        type="button"
                        onClick={() => closeAssetTab(tab.assetId)}
                        aria-label={`Close ${tab.symbol}`}
                        className="rounded p-0.5 text-zinc-500 hover:text-white"
                      >
                        <X className="h-2.5 w-2.5" />
                      </button>
                    )}
                  </div>
                );
              })}
            </div>

            {/* Floating Active Indicator Chips (Quotex-style below pair bar) */}
            {activeIndicators.length > 0 && (
              <div className="pointer-events-auto absolute left-7 top-12 z-20 flex flex-wrap gap-1.5">
                {activeIndicators.map((ind) => {
                  const key = ind.instanceId ?? ind.id;
                  const periodLabel = ind.settings.period
                    ? `(${ind.settings.period})`
                    : "";
                  return (
                    <div
                      key={key}
                      className={`inline-flex items-center gap-1.5 rounded-lg border border-[#292929] bg-[#101010]/90 px-2.5 py-1 text-[10px] font-semibold backdrop-blur-sm ${
                        ind.visibility ? "text-white" : "text-slate-500 opacity-60"
                      }`}
                    >
                      <span
                        className="h-2 w-2 rounded-full"
                        style={{ backgroundColor: String(ind.settings.color ?? "#D6A94F") }}
                      />
                      <button
                        type="button"
                        onClick={() => setEditingIndicatorId(key)}
                        className="hover:text-champagne"
                      >
                        {ind.id.toUpperCase()}
                        {periodLabel}
                      </button>
                      <button
                        type="button"
                        aria-label={ind.visibility ? `Hide ${ind.id}` : `Show ${ind.id}`}
                        onClick={() => {
                          toggleIndicatorVisibility(key);
                          if (ind.backendId) {
                            chartAnalysisService
                              .updateIndicatorConfig(ind.backendId, {
                                visibility: !ind.visibility,
                              })
                              .catch(() => {});
                          }
                        }}
                        className="text-zinc-400 hover:text-white"
                      >
                        {ind.visibility ? (
                          <Eye className="h-3 w-3" />
                        ) : (
                          <EyeOff className="h-3 w-3" />
                        )}
                      </button>
                      <button
                        type="button"
                        aria-label={`Remove ${ind.id}`}
                        onClick={() => {
                          removeActiveIndicator(key);
                          handlePersistRemoveIndicator(key);
                        }}
                        className="text-zinc-400 hover:text-[#F05D5E]"
                      >
                        <X className="h-3 w-3" />
                      </button>
                    </div>
                  );
                })}
              </div>
            )}

            {/* Floating Bottom-Left Quotex-style Vertical Controls */}
            <div className="pointer-events-auto absolute bottom-3 left-6 z-20 flex flex-col items-center gap-1.5 text-[11px]">
              <button
                type="button"
                onClick={() => setDrawingToolbarOpen(!drawingToolbarOpen)}
                aria-label="Quick toggle drawings"
                title="Toggle Drawing Tools"
                className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#2A2A31] bg-[#17171B]/90 shadow-lg backdrop-blur-md transition ${
                  drawingToolbarOpen
                    ? "border-[#C9A24B] bg-[#C9A24B] text-black"
                    : "text-zinc-300 hover:border-zinc-500 hover:text-white"
                }`}
              >
                <PenTool className="h-3.5 w-3.5" />
              </button>

              <div className="relative">
                <button
                  type="button"
                  onClick={() => {
                    setTfPopoverOpen((v) => !v);
                    setChartTypePopoverOpen(false);
                  }}
                  aria-label="Chart timeframe popover"
                  title="Select Chart Timeframe"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#2A2A31] bg-white font-mono text-[11px] font-bold text-[#0E0E10] shadow-lg transition hover:bg-[#E3C77E]"
                >
                  {timeframe}
                </button>
                {tfPopoverOpen && (
                  <div className="absolute bottom-0 left-10 z-30 w-56 rounded-xl border border-[#2A2A31] bg-[#17171B]/95 p-2 shadow-2xl backdrop-blur-md">
                    <div className="grid grid-cols-4 gap-1">
                      {CHART_TIMEFRAME_GRID.map((tf) => {
                        const supported =
                          !asset?.supported_timeframes?.length ||
                          asset.supported_timeframes.includes(tf);
                        const active = timeframe === tf;
                        return (
                          <button
                            key={tf}
                            type="button"
                            disabled={!supported}
                            onClick={() => {
                              setTimeframe(tf);
                              setTfPopoverOpen(false);
                            }}
                            className={`rounded-md py-1.5 font-mono text-[11px] font-medium transition ${
                              active
                                ? "bg-[#C9A24B] font-bold text-black"
                                : supported
                                ? "text-zinc-200 hover:bg-[#222228] hover:text-white"
                                : "cursor-not-allowed text-zinc-600"
                            }`}
                          >
                            {tf}
                          </button>
                        );
                      })}
                    </div>
                  </div>
                )}
              </div>

              <div className="relative">
                <button
                  type="button"
                  onClick={() => {
                    setChartTypePopoverOpen((v) => !v);
                    setTfPopoverOpen(false);
                  }}
                  aria-label="Select chart mode"
                  title="Select Chart Type"
                  className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#2A2A31] bg-[#17171B]/90 text-zinc-300 shadow-lg backdrop-blur-md transition hover:border-zinc-500 hover:text-white"
                >
                  <CandlestickChart className="h-3.5 w-3.5" />
                </button>
                {chartTypePopoverOpen && (
                  <div className="absolute bottom-0 left-10 z-30 w-36 rounded-xl border border-[#2A2A31] bg-[#17171B]/95 p-1.5 shadow-2xl backdrop-blur-md">
                    {(["candlestick", "line", "area"] as const).map((ct) => (
                      <button
                        key={ct}
                        type="button"
                        onClick={() => {
                          setChartType(ct);
                          setChartTypePopoverOpen(false);
                        }}
                        className={`block w-full rounded-lg px-2.5 py-1.5 text-left text-xs capitalize transition ${
                          chartType === ct
                            ? "bg-[#C9A24B]/20 font-semibold text-[#E3C77E]"
                            : "text-zinc-300 hover:bg-[#222228] hover:text-white"
                        }`}
                      >
                        {ct}
                      </button>
                    ))}
                  </div>
                )}
              </div>

              <button
                type="button"
                onClick={() => setIndicatorPanelOpen(!indicatorPanelOpen)}
                aria-label="Indicators"
                title="Indicators"
                className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#2A2A31] bg-[#17171B]/90 shadow-lg backdrop-blur-md transition ${
                  indicatorPanelOpen
                    ? "border-[#C9A24B] bg-[#C9A24B] text-black"
                    : "text-zinc-300 hover:border-zinc-500 hover:text-white"
                }`}
              >
                <Activity className="h-3.5 w-3.5" />
              </button>

              <button
                type="button"
                onClick={() => setAiAnalysisOpen(true)}
                aria-label="AI Chart Explanation"
                title="AI Chart Explanation"
                className={`inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#2A2A31] bg-[#17171B]/90 shadow-lg backdrop-blur-md transition ${
                  aiAnalysisOpen
                    ? "border-[#C9A24B] bg-[#C9A24B] text-black"
                    : "text-zinc-300 hover:border-[#C9A24B]/50 hover:text-[#E3C77E]"
                }`}
              >
                <Sparkles className="h-3.5 w-3.5" />
              </button>
            </div>

            {/* Floating Bottom-Center Zoom Controls */}
            <div className="pointer-events-auto absolute bottom-3 left-1/2 z-20 flex -translate-x-1/2 items-center gap-1 rounded-lg border border-[#2A2A31] bg-[#17171B]/90 p-1 shadow-lg backdrop-blur-md">
              <button
                type="button"
                onClick={zoomOut}
                aria-label="Quick zoom out"
                title="Zoom Out"
                className="inline-flex h-6 w-6 items-center justify-center rounded text-zinc-300 hover:bg-[#222228] hover:text-white"
              >
                <ZoomOut className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={zoomIn}
                aria-label="Quick zoom in"
                title="Zoom In"
                className="inline-flex h-6 w-6 items-center justify-center rounded text-zinc-300 hover:bg-[#222228] hover:text-white"
              >
                <ZoomIn className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          {/* Synchronized Separate Oscillator Panes */}
          {paneIndicators.map(({ instance, result }) => {
            const key = instance.instanceId ?? instance.id;
            return (
              <OscillatorPane
                key={key}
                title={instance.id.toUpperCase()}
                result={result}
                onOpenSettings={() => setEditingIndicatorId(key)}
                onRemove={() => {
                  removeActiveIndicator(key);
                  handlePersistRemoveIndicator(key);
                }}
              />
            );
          })}
        </div>
      </div>

      <IndicatorPanel
        volumeAvailable={volumeAvailable}
        onAddPersist={handlePersistAddIndicator}
        onRemovePersist={handlePersistRemoveIndicator}
      />

      <Suspense fallback={null}>
        <IndicatorSettingsModal
          onPersistUpdate={(targetKey, settings, visibility) => {
            const match = activeIndicators.find(
              (i) => (i.instanceId ?? i.id) === targetKey || i.id === targetKey
            );
            if (match?.backendId) {
              chartAnalysisService
                .updateIndicatorConfig(match.backendId, {
                  configuration_json: settings,
                  visibility,
                })
                .catch(() => {});
            }
          }}
        />

        <ChartTemplatesModal
          assetId={asset?.id ?? null}
          marketType={asset?.market_type}
          timeframe={timeframe}
        />

        {aiAnalysisOpen && (
          <AiChartAnalysisModal
            open={aiAnalysisOpen}
            onClose={() => setAiAnalysisOpen(false)}
            asset={asset}
            timeframe={timeframe}
            candles={candles}
            overlayResults={overlayResults}
            oscillatorResults={paneIndicators.map((p) => p.result)}
            layers={intelligenceLayers}
            onToggleLayer={(layer) =>
              setIntelligenceLayers((prev) => ({ ...prev, [layer]: !prev[layer] }))
            }
            onAnalysisLoaded={setIntelligenceData}
          />
        )}
      </Suspense>
    </div>
  );
}
