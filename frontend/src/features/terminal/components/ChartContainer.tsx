import {
  Activity,
  AlertTriangle,
  PenTool,
  SlidersHorizontal,
  WifiOff,
  X,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { useEffect, useMemo, useRef } from "react";
import { LoadingSpinner } from "../../../components/common/LoadingSpinner";
import { StatusBadge } from "../../../components/common/StatusBadge";
import type { Asset } from "../../../types/market";
import { useMarketWebSocket } from "../hooks/useMarketWebSocket";
import { useAssetCandles, useAssetQuote } from "../hooks/useTerminalData";
import {
  chartAnalysisService,
  type ChartDrawingData,
} from "../services/chartAnalysisService";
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
import { ChartTemplatesModal } from "./ChartTemplatesModal";
import { ChartToolbar } from "./ChartToolbar";
import { DrawingOverlay } from "./DrawingOverlay";
import { DrawingToolbar } from "./DrawingToolbar";
import { IndicatorPanel } from "./IndicatorPanel";
import { IndicatorSettingsModal } from "./IndicatorSettingsModal";
import { LightweightChartCanvas } from "./LightweightChartCanvas";
import { MarketStatus } from "./MarketStatus";
import { OscillatorPane } from "./OscillatorPane";

interface ChartContainerProps {
  asset: Asset | null;
  isLoading: boolean;
  connectionStatus: MarketConnectionStatus;
}

export function ChartContainer({
  asset,
  isLoading,
  connectionStatus,
}: ChartContainerProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const {
    timeframe,
    chartType,
    zoomLevel,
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
    removeActiveIndicator,
    setEditingIndicatorId,
    setDrawings,
  } = useChartAnalysisStore();

  const quoteQuery = useAssetQuote(asset?.id ?? null, asset?.market_type);
  const candlesQuery = useAssetCandles(
    asset?.id ?? null,
    timeframe,
    asset?.market_type
  );

  useMarketWebSocket(asset?.id ?? null, () => {
    quoteQuery.refetch();
  });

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

  const paneResults = useMemo(
    () => calculatedIndicators.filter((r) => r.placement === "pane"),
    [calculatedIndicators]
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

  const handlePersistRemoveIndicator = (indicatorId: string) => {
    const match = activeIndicators.find((i) => i.id === indicatorId);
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
  const effectiveStatus: MarketConnectionStatus =
    quote?.status === "CONNECTED"
      ? "connected"
      : quote?.status === "STALE" || quote?.status === "DELAYED"
      ? "delayed"
      : quote?.status === "UNAVAILABLE"
      ? "unavailable"
      : connectionStatus;

  return (
    <div
      ref={containerRef}
      className="flex min-h-[380px] flex-1 flex-col overflow-hidden bg-[#050505]"
    >
      {/* Chart Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#292929] bg-[#0B0B0B] px-3 py-2">
        <div className="flex flex-wrap items-center gap-2.5">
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
            {quote?.price
              ? `Price: ${Number(quote.price).toFixed(asset?.price_precision ?? 2)}`
              : "Price: — (No live feed)"}
          </span>
          {quote?.provider && (
            <span className="font-mono text-[10px] text-slate-500">
              {quote.provider}
            </span>
          )}
          <MarketStatus status={effectiveStatus} />
          {quote?.timestamp && (
            <span className="text-slate-500">
              Updated: {new Date(quote.timestamp).toLocaleTimeString()}
            </span>
          )}
        </div>
      </div>

      {/* Stale data warning */}
      {quote?.is_stale && (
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

      {/* Chart Toolbar */}
      <ChartToolbar
        supportedTimeframes={asset?.supported_timeframes ?? []}
        onToggleFullscreen={handleToggleFullscreen}
        onClearDrawings={handleClearDrawings}
      />

      {/* Chart Body + Drawing Toolbar */}
      <div className="flex min-h-0 flex-1 overflow-hidden">
        <DrawingToolbar />

        <div className="flex min-h-0 flex-1 flex-col overflow-y-auto">
          <div className="relative flex min-h-[280px] flex-1 flex-col items-center justify-center">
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
                chartType={chartType}
                crosshairEnabled={crosshairEnabled}
                zoomLevel={zoomLevel}
                overlayResults={overlayResults}
              />
            )}

            <DrawingOverlay
              onCreateDrawing={handlePersistCreateDrawing}
              onUpdateDrawing={handlePersistUpdateDrawing}
              onDeleteDrawing={handlePersistDeleteDrawing}
            />

            {/* Floating Active Indicator Chips (Quotex-style top-left) */}
            {activeIndicators.length > 0 && (
              <div className="pointer-events-auto absolute left-3 top-3 z-20 flex flex-wrap gap-1.5">
                {activeIndicators.map((ind) => (
                  <div
                    key={ind.id}
                    className="inline-flex items-center gap-1.5 rounded-lg border border-[#292929] bg-[#101010]/90 px-2.5 py-1 text-[10px] font-semibold text-white backdrop-blur-sm"
                  >
                    <span
                      className="h-2 w-2 rounded-full"
                      style={{ backgroundColor: String(ind.settings.color ?? "#D6A94F") }}
                    />
                    <button
                      type="button"
                      onClick={() => setEditingIndicatorId(ind.id)}
                      className="hover:text-champagne"
                    >
                      {ind.id.toUpperCase()}
                    </button>
                    <button
                      type="button"
                      aria-label={`Remove ${ind.id}`}
                      onClick={() => {
                        removeActiveIndicator(ind.id);
                        handlePersistRemoveIndicator(ind.id);
                      }}
                      className="text-zinc-400 hover:text-[#F05D5E]"
                    >
                      <X className="h-3 w-3" />
                    </button>
                  </div>
                ))}
              </div>
            )}

            {/* Floating Bottom-Left Quotex-style Controls */}
            <div className="pointer-events-auto absolute bottom-3 left-3 z-20 flex items-center gap-1 rounded-xl border border-[#292929] bg-[#101010]/90 p-1 text-[11px] shadow-xl backdrop-blur-md">
              <button
                type="button"
                onClick={() => setIndicatorPanelOpen(!indicatorPanelOpen)}
                aria-label="Quick toggle indicators"
                title="Toggle Indicators"
                className={`inline-flex h-7 w-7 items-center justify-center rounded-lg transition ${
                  indicatorPanelOpen
                    ? "bg-gold text-black"
                    : "text-zinc-300 hover:bg-[#151515] hover:text-white"
                }`}
              >
                <Activity className="h-3.5 w-3.5" />
              </button>
              <span className="rounded-lg bg-[#151515] px-2 py-1 font-mono font-bold text-champagne">
                {timeframe}
              </span>
              <button
                type="button"
                onClick={() => setDrawingToolbarOpen(!drawingToolbarOpen)}
                aria-label="Quick toggle drawings"
                title="Toggle Drawing Tools"
                className={`inline-flex h-7 w-7 items-center justify-center rounded-lg transition ${
                  drawingToolbarOpen
                    ? "bg-gold text-black"
                    : "text-zinc-300 hover:bg-[#151515] hover:text-white"
                }`}
              >
                <PenTool className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={zoomOut}
                aria-label="Quick zoom out"
                title="Zoom Out"
                className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-zinc-300 hover:bg-[#151515] hover:text-white"
              >
                <ZoomOut className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={zoomIn}
                aria-label="Quick zoom in"
                title="Zoom In"
                className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-zinc-300 hover:bg-[#151515] hover:text-white"
              >
                <ZoomIn className="h-3.5 w-3.5" />
              </button>
              <button
                type="button"
                onClick={() => setIndicatorPanelOpen(true)}
                aria-label="Quick indicator settings"
                title="Indicator Settings"
                className="inline-flex h-7 w-7 items-center justify-center rounded-lg text-zinc-300 hover:bg-[#151515] hover:text-champagne"
              >
                <SlidersHorizontal className="h-3.5 w-3.5" />
              </button>
            </div>
          </div>

          {/* Synchronized Separate Oscillator Panes */}
          {paneResults.map((res) => (
            <OscillatorPane
              key={res.indicatorId}
              title={res.indicatorId.toUpperCase()}
              result={res}
              onOpenSettings={() => setEditingIndicatorId(res.indicatorId)}
              onRemove={() => {
                removeActiveIndicator(res.indicatorId);
                handlePersistRemoveIndicator(res.indicatorId);
              }}
            />
          ))}
        </div>
      </div>

      <IndicatorPanel
        volumeAvailable={volumeAvailable}
        onAddPersist={handlePersistAddIndicator}
        onRemovePersist={handlePersistRemoveIndicator}
      />

      <IndicatorSettingsModal
        onPersistUpdate={(id, settings, visibility) => {
          const match = activeIndicators.find((i) => i.id === id);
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
    </div>
  );
}
