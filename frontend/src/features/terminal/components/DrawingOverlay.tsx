import { Eye, EyeOff, Lock, Trash2, Unlock } from "lucide-react";
import { useRef, useState } from "react";
import type { ChartDrawingData } from "../services/chartAnalysisService";
import {
  useChartAnalysisStore,
  type ChartDrawingItem,
} from "../stores/useChartAnalysisStore";
import { useTerminalStore } from "../stores/useTerminalStore";

interface DrawingOverlayProps {
  onCreateDrawing?: (drawingType: string, data: ChartDrawingData) => void;
  onUpdateDrawing?: (item: ChartDrawingItem) => void;
  onDeleteDrawing?: (item: ChartDrawingItem) => void;
}

const DEFAULT_FIB_LEVELS = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1];

export function DrawingOverlay({
  onCreateDrawing,
  onUpdateDrawing,
  onDeleteDrawing,
}: DrawingOverlayProps) {
  const svgRef = useRef<SVGSVGElement>(null);
  const { activeDrawingTool, setActiveDrawingTool } = useTerminalStore();
  const {
    drawings,
    selectedDrawingId,
    setSelectedDrawingId,
    addDrawing,
    updateDrawingLocal,
    deleteDrawingLocal,
  } = useChartAnalysisStore();

  const [draft, setDraft] = useState<{
    x1: number;
    y1: number;
    x2: number;
    y2: number;
  } | null>(null);

  const isDrawingMode =
    activeDrawingTool !== "cursor" && activeDrawingTool !== "crosshair";

  const toNormCoords = (clientX: number, clientY: number) => {
    const rect = svgRef.current?.getBoundingClientRect();
    if (!rect || rect.width === 0 || rect.height === 0) {
      return { x: 0.5, y: 0.5 };
    }
    return {
      x: Math.max(0, Math.min(1, (clientX - rect.left) / rect.width)),
      y: Math.max(0, Math.min(1, (clientY - rect.top) / rect.height)),
    };
  };

  const handlePointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!isDrawingMode) {
      setSelectedDrawingId(null);
      return;
    }
    const { x, y } = toNormCoords(e.clientX, e.clientY);
    setDraft({ x1: x, y1: y, x2: x, y2: y });
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!draft) return;
    const { x, y } = toNormCoords(e.clientX, e.clientY);
    setDraft({ ...draft, x2: x, y2: y });
  };

  const handlePointerUp = () => {
    if (!draft) return;
    const data: ChartDrawingData = {
      x1: draft.x1,
      y1: draft.y1,
      x2: draft.x2,
      y2: draft.y2,
      color: "#c8ff29",
      lineWidth: 2,
      lineStyle: "solid",
      fillOpacity: 0.12,
      fibLevels:
        activeDrawingTool === "fib_retracement"
          ? DEFAULT_FIB_LEVELS
          : undefined,
      text: activeDrawingTool === "text" ? "Note" : undefined,
    };
    const item: ChartDrawingItem = {
      localId: `drw-${Date.now()}-${Math.random().toString(36).slice(2, 7)}`,
      drawingType: activeDrawingTool,
      data,
    };
    addDrawing(item);
    onCreateDrawing?.(activeDrawingTool, data);
    setDraft(null);
    setActiveDrawingTool("cursor");
  };

  const selected = drawings.find((d) => d.localId === selectedDrawingId) ?? null;

  const renderShape = (
    type: string,
    d: ChartDrawingData,
    key: string,
    isSelected: boolean
  ) => {
    if (d.hidden) return null;
    const dash =
      d.lineStyle === "dashed"
        ? "6 4"
        : d.lineStyle === "dotted"
        ? "2 3"
        : undefined;
    const stroke = isSelected ? "#ffffff" : d.color;
    const x1 = `${d.x1 * 100}%`;
    const y1 = `${d.y1 * 100}%`;
    const x2 = `${d.x2 * 100}%`;
    const y2 = `${d.y2 * 100}%`;

    const onSelect = (ev: React.MouseEvent) => {
      ev.stopPropagation();
      setSelectedDrawingId(key);
    };

    switch (type) {
      case "horizontal_line":
        return (
          <line
            key={key}
            x1="0%"
            y1={y1}
            x2="100%"
            y2={y1}
            stroke={stroke}
            strokeWidth={d.lineWidth}
            strokeDasharray={dash}
            onClick={onSelect}
            className="cursor-pointer pointer-events-auto"
          />
        );
      case "vertical_line":
        return (
          <line
            key={key}
            x1={x1}
            y1="0%"
            x2={x1}
            y2="100%"
            stroke={stroke}
            strokeWidth={d.lineWidth}
            strokeDasharray={dash}
            onClick={onSelect}
            className="cursor-pointer pointer-events-auto"
          />
        );
      case "rectangle":
      case "price_range": {
        const rx = `${Math.min(d.x1, d.x2) * 100}%`;
        const ry = `${Math.min(d.y1, d.y2) * 100}%`;
        const rw = `${Math.abs(d.x2 - d.x1) * 100}%`;
        const rh = `${Math.abs(d.y2 - d.y1) * 100}%`;
        return (
          <rect
            key={key}
            x={rx}
            y={ry}
            width={rw}
            height={rh}
            stroke={stroke}
            strokeWidth={d.lineWidth}
            strokeDasharray={dash}
            fill={d.color}
            fillOpacity={d.fillOpacity ?? 0.12}
            onClick={onSelect}
            className="cursor-pointer pointer-events-auto"
          />
        );
      }
      case "circle": {
        const cx = `${((d.x1 + d.x2) / 2) * 100}%`;
        const cy = `${((d.y1 + d.y2) / 2) * 100}%`;
        const r = `${Math.hypot(d.x2 - d.x1, d.y2 - d.y1) * 50}%`;
        return (
          <circle
            key={key}
            cx={cx}
            cy={cy}
            r={r}
            stroke={stroke}
            strokeWidth={d.lineWidth}
            fill={d.color}
            fillOpacity={d.fillOpacity ?? 0.12}
            onClick={onSelect}
            className="cursor-pointer pointer-events-auto"
          />
        );
      }
      case "fib_retracement":
      case "fib_extension": {
        const levels = d.fibLevels ?? DEFAULT_FIB_LEVELS;
        const dy = d.y2 - d.y1;
        return (
          <g key={key} onClick={onSelect} className="cursor-pointer pointer-events-auto">
            {levels.map((lvl) => {
              const ly = `${(d.y1 + dy * lvl) * 100}%`;
              return (
                <g key={lvl}>
                  <line
                    x1={x1}
                    y1={ly}
                    x2={x2}
                    y2={ly}
                    stroke={stroke}
                    strokeWidth={1}
                    strokeDasharray="4 3"
                  />
                  <text
                    x={x1}
                    y={ly}
                    fill={d.color}
                    fontSize="10"
                    dy="-3"
                  >
                    {(lvl * 100).toFixed(1)}%
                  </text>
                </g>
              );
            })}
          </g>
        );
      }
      case "text":
        return (
          <text
            key={key}
            x={x1}
            y={y1}
            fill={stroke}
            fontSize="12"
            fontWeight="600"
            onClick={onSelect}
            className="cursor-pointer pointer-events-auto"
          >
            {d.text ?? "Annotation"}
          </text>
        );
      default:
        // trendline, ray, arrow, parallel_channel
        return (
          <line
            key={key}
            x1={x1}
            y1={y1}
            x2={x2}
            y2={y2}
            stroke={stroke}
            strokeWidth={d.lineWidth}
            strokeDasharray={dash}
            onClick={onSelect}
            className="cursor-pointer pointer-events-auto"
          />
        );
    }
  };

  return (
    <>
      <svg
        ref={svgRef}
        data-testid="drawing-overlay-svg"
        onPointerDown={handlePointerDown}
        onPointerMove={handlePointerMove}
        onPointerUp={handlePointerUp}
        className={`absolute inset-0 z-10 h-full w-full ${
          isDrawingMode ? "cursor-crosshair pointer-events-auto" : "pointer-events-none"
        }`}
      >
        {drawings.map((item) =>
          renderShape(
            item.drawingType,
            item.data,
            item.localId,
            item.localId === selectedDrawingId
          )
        )}
        {draft &&
          renderShape(
            activeDrawingTool,
            {
              ...draft,
              color: "#c8ff29",
              lineWidth: 2,
              lineStyle: "solid",
            },
            "draft-preview",
            false
          )}
      </svg>

      {selected && (
        <div
          role="toolbar"
          aria-label="Selected drawing properties"
          className="absolute left-3 top-3 z-20 flex items-center gap-2 rounded-lg border border-borderSubtle bg-surface/95 px-2.5 py-1.5 text-xs shadow-xl"
        >
          <input
            type="color"
            aria-label="Drawing color"
            value={selected.data.color}
            disabled={selected.data.locked}
            onChange={(e) => {
              const nextData = { ...selected.data, color: e.target.value };
              updateDrawingLocal(selected.localId, nextData);
              onUpdateDrawing?.({ ...selected, data: nextData });
            }}
            className="h-5 w-6 rounded border border-borderSubtle bg-canvas"
          />
          <button
            type="button"
            aria-label={selected.data.locked ? "Unlock drawing" : "Lock drawing"}
            onClick={() => {
              const nextData = { ...selected.data, locked: !selected.data.locked };
              updateDrawingLocal(selected.localId, nextData);
              onUpdateDrawing?.({ ...selected, data: nextData });
            }}
            className="rounded p-1 text-slate-300 hover:bg-elevated"
          >
            {selected.data.locked ? <Lock className="h-3.5 w-3.5" /> : <Unlock className="h-3.5 w-3.5" />}
          </button>
          <button
            type="button"
            aria-label={selected.data.hidden ? "Show drawing" : "Hide drawing"}
            onClick={() => {
              const nextData = { ...selected.data, hidden: !selected.data.hidden };
              updateDrawingLocal(selected.localId, nextData);
              onUpdateDrawing?.({ ...selected, data: nextData });
            }}
            className="rounded p-1 text-slate-300 hover:bg-elevated"
          >
            {selected.data.hidden ? <EyeOff className="h-3.5 w-3.5" /> : <Eye className="h-3.5 w-3.5" />}
          </button>
          <button
            type="button"
            aria-label="Delete selected drawing"
            onClick={() => {
              deleteDrawingLocal(selected.localId);
              onDeleteDrawing?.(selected);
            }}
            className="rounded p-1 text-rose-400 hover:bg-elevated"
          >
            <Trash2 className="h-3.5 w-3.5" />
          </button>
        </div>
      )}
    </>
  );
}
