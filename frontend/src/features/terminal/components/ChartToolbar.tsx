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
  } = useTerminalStore();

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
    <div className="relative flex flex-wrap items-center justify-between gap-2 border-b border-borderSubtle bg-surface px-3 py-2">
      <div className="flex flex-wrap items-center gap-2">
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
        <div className="absolute right-3 top-11 z-30 w-56 rounded-lg border border-borderSubtle bg-surface p-3 text-xs shadow-xl">
          <p className="font-semibold text-white">Chart Preferences</p>
          <p className="mt-1 text-[11px] text-slate-400">
            Theme: Dark Obsidian (default)
          </p>
          <p className="mt-1 text-[11px] text-slate-400">
            Active Tool: {useTerminalStore.getState().activeDrawingTool}
          </p>
        </div>
      )}
    </div>
  );
}
