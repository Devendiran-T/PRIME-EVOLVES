import {
  Activity,
  Bookmark,
  Crosshair,
  Maximize2,
  Minimize2,
  PenTool,
  Redo2,
  RotateCcw,
  SlidersHorizontal,
  Trash2,
  Undo2,
  ZoomIn,
  ZoomOut,
} from "lucide-react";
import { useChartAnalysisStore } from "../stores/useChartAnalysisStore";
import { useTerminalStore } from "../stores/useTerminalStore";
import { marketService } from "../../../services/marketService";
import type { ChartAppearancePreferences } from "../types/terminal";
import { ChartTypeSelector } from "./ChartTypeSelector";
import { TimeframeSelector } from "./TimeframeSelector";

interface ChartToolbarProps {
  supportedTimeframes: string[];
  onToggleFullscreen: () => void;
  onClearDrawings?: () => void;
}

export function ChartToolbar({
  supportedTimeframes,
  onToggleFullscreen,
  onClearDrawings,
}: ChartToolbarProps) {
  const {
    timeframe,
    setTimeframe,
    chartType,
    setChartType,
    zoomLevel,
    zoomIn,
    zoomOut,
    resetZoom,
    crosshairEnabled,
    toggleCrosshair,
    isFullscreen,
    setIndicatorPanelOpen,
    drawingToolbarOpen,
    setDrawingToolbarOpen,
    chartSettingsOpen,
    setChartSettingsOpen,
    chartPreferences,
    updateChartPreferences,
  } = useTerminalStore();

  const applyAndSavePrefs = (patch: Partial<ChartAppearancePreferences>) => {
    updateChartPreferences(patch);
    marketService
      .saveChartPreferences({
        ...(patch.displayTimezone !== undefined
          ? { display_timezone: patch.displayTimezone }
          : {}),
        ...(patch.showGrid !== undefined ? { show_grid: patch.showGrid } : {}),
        ...(patch.showPriceScale !== undefined
          ? { show_price_scale: patch.showPriceScale }
          : {}),
        ...(patch.showTimeScale !== undefined
          ? { show_time_scale: patch.showTimeScale }
          : {}),
        ...(patch.showLastPriceLine !== undefined
          ? { show_last_price_line: patch.showLastPriceLine }
          : {}),
        ...(patch.upColor !== undefined ? { up_color: patch.upColor } : {}),
        ...(patch.downColor !== undefined ? { down_color: patch.downColor } : {}),
        ...(patch.backgroundColor !== undefined
          ? { background_color: patch.backgroundColor }
          : {}),
      })
      .catch(() => {});
  };

  const {
    activeIndicators,
    drawings,
    undoStack,
    redoStack,
    undoDrawing,
    redoDrawing,
    clearDrawingsLocal,
    setTemplatesModalOpen,
  } = useChartAnalysisStore();

  return (
    <div className="relative flex items-center justify-between gap-2 overflow-x-auto whitespace-nowrap border-b border-borderSubtle bg-surface px-3 py-1">
      <div className="flex shrink-0 items-center gap-1.5">
        <TimeframeSelector
          supportedTimeframes={supportedTimeframes}
          value={timeframe}
          onChange={setTimeframe}
        />
        <ChartTypeSelector value={chartType} onChange={setChartType} />

        <button
          type="button"
          onClick={() => setIndicatorPanelOpen(true)}
          className="inline-flex items-center gap-1.5 rounded-md border border-borderSubtle bg-canvas px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-elevated"
        >
          <Activity className="h-3.5 w-3.5 text-accent" />
          <span>Indicators</span>
          {activeIndicators.length > 0 && (
            <span className="rounded bg-accent/20 px-1 font-mono text-[10px] text-accent">
              {activeIndicators.length}
            </span>
          )}
        </button>

        <button
          type="button"
          onClick={() => setDrawingToolbarOpen(!drawingToolbarOpen)}
          aria-pressed={drawingToolbarOpen}
          className={`inline-flex items-center gap-1.5 rounded-md border px-2.5 py-1 text-xs font-medium ${
            drawingToolbarOpen
              ? "border-accent/50 bg-accent/15 text-accent"
              : "border-borderSubtle bg-canvas text-slate-300 hover:bg-elevated"
          }`}
        >
          <PenTool className="h-3.5 w-3.5" />
          <span className="hidden sm:inline">Drawings</span>
        </button>

        <button
          type="button"
          onClick={() => setTemplatesModalOpen(true)}
          className="inline-flex items-center gap-1.5 rounded-md border border-borderSubtle bg-canvas px-2.5 py-1 text-xs font-medium text-slate-200 hover:bg-elevated"
        >
          <Bookmark className="h-3.5 w-3.5 text-accent" />
          <span className="hidden sm:inline">Templates</span>
        </button>

        <div className="flex items-center gap-0.5 border-l border-borderSubtle pl-2">
          <button
            type="button"
            title="Undo drawing"
            aria-label="Undo drawing"
            disabled={undoStack.length === 0}
            onClick={undoDrawing}
            className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-white disabled:opacity-30"
          >
            <Undo2 className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            title="Redo drawing"
            aria-label="Redo drawing"
            disabled={redoStack.length === 0}
            onClick={redoDrawing}
            className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-white disabled:opacity-30"
          >
            <Redo2 className="h-3.5 w-3.5" />
          </button>
          <button
            type="button"
            title="Clear all drawings"
            aria-label="Clear all drawings"
            disabled={drawings.length === 0}
            onClick={() => {
              clearDrawingsLocal();
              onClearDrawings?.();
            }}
            className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-rose-400 disabled:opacity-30"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      </div>

      <div className="flex items-center gap-1">
        <button
          type="button"
          title="Zoom in"
          aria-label="Zoom in"
          onClick={zoomIn}
          className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-white"
        >
          <ZoomIn className="h-3.5 w-3.5" />
        </button>
        <span className="hidden font-mono text-[10px] text-slate-500 sm:inline">
          {zoomLevel}%
        </span>
        <button
          type="button"
          title="Zoom out"
          aria-label="Zoom out"
          onClick={zoomOut}
          className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-white"
        >
          <ZoomOut className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          title="Reset zoom"
          aria-label="Reset zoom"
          onClick={resetZoom}
          className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-white"
        >
          <RotateCcw className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          title="Toggle crosshair"
          aria-label="Toggle crosshair"
          aria-pressed={crosshairEnabled}
          onClick={toggleCrosshair}
          className={`rounded p-1.5 ${
            crosshairEnabled
              ? "bg-accent/15 text-accent"
              : "text-slate-400 hover:bg-elevated hover:text-white"
          }`}
        >
          <Crosshair className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          title="Chart settings"
          aria-label="Chart settings"
          onClick={() => setChartSettingsOpen(!chartSettingsOpen)}
          className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-white"
        >
          <SlidersHorizontal className="h-3.5 w-3.5" />
        </button>
        <button
          type="button"
          title={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
          aria-label={isFullscreen ? "Exit fullscreen" : "Fullscreen"}
          onClick={onToggleFullscreen}
          className="rounded p-1.5 text-slate-400 hover:bg-elevated hover:text-white"
        >
          {isFullscreen ? (
            <Minimize2 className="h-3.5 w-3.5" />
          ) : (
            <Maximize2 className="h-3.5 w-3.5" />
          )}
        </button>
      </div>

      {chartSettingsOpen && (
        <div
          role="dialog"
          aria-label="Chart Preferences"
          className="absolute right-3 top-11 z-30 w-64 space-y-3 rounded-xl border border-borderSubtle bg-[#101010] p-3.5 text-xs shadow-2xl"
        >
          <div className="flex items-center justify-between border-b border-borderSubtle pb-2">
            <p className="font-semibold text-white">Chart Preferences</p>
            <button
              type="button"
              onClick={() => setChartSettingsOpen(false)}
              className="text-[11px] text-slate-400 hover:text-white"
            >
              Done
            </button>
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="chart-timezone-select"
              className="block text-[11px] font-medium text-slate-400"
            >
              Display Timezone
            </label>
            <select
              id="chart-timezone-select"
              value={chartPreferences.displayTimezone}
              onChange={(e) =>
                applyAndSavePrefs({ displayTimezone: e.target.value })
              }
              className="w-full rounded-lg border border-borderSubtle bg-canvas px-2.5 py-1.5 text-xs text-white"
            >
              <option value="UTC">UTC</option>
              <option value="LOCAL">Browser Local Time</option>
              <option value="America/New_York">New York (ET)</option>
              <option value="Europe/London">London (GMT/BST)</option>
              <option value="Asia/Tokyo">Tokyo (JST)</option>
              <option value="Asia/Kolkata">India (IST)</option>
            </select>
          </div>

          <div className="space-y-1.5">
            <label
              htmlFor="chart-palette-select"
              className="block text-[11px] font-medium text-slate-400"
            >
              Candle Theme
            </label>
            <select
              id="chart-palette-select"
              value={`${chartPreferences.upColor}|${chartPreferences.downColor}`}
              onChange={(e) => {
                const [upColor, downColor] = e.target.value.split("|");
                applyAndSavePrefs({ upColor, downColor });
              }}
              className="w-full rounded-lg border border-borderSubtle bg-canvas px-2.5 py-1.5 text-xs text-white"
            >
              <option value="#20C997|#F05D5E">Emerald / Crimson</option>
              <option value="#D6A94F|#F05D5E">Prime Gold / Crimson</option>
              <option value="#10B981|#EF4444">Classic Green / Red</option>
            </select>
          </div>

          <div className="space-y-2 border-t border-borderSubtle pt-2.5">
            {(
              [
                { key: "showGrid", label: "Show Grid Lines" },
                { key: "showPriceScale", label: "Show Price Scale" },
                { key: "showTimeScale", label: "Show Time Scale" },
                { key: "showLastPriceLine", label: "Show Last-Price Line" },
              ] as const
            ).map((opt) => (
              <label
                key={opt.key}
                className="flex cursor-pointer items-center justify-between text-[11px] text-slate-300"
              >
                <span>{opt.label}</span>
                <input
                  type="checkbox"
                  checked={chartPreferences[opt.key]}
                  onChange={(e) =>
                    applyAndSavePrefs({ [opt.key]: e.target.checked })
                  }
                  className="rounded border-borderSubtle bg-canvas"
                />
              </label>
            ))}
          </div>
        </div>
      )}
    </div>
  );
}
