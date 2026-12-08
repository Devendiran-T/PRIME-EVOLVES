import { Copy, Eye, EyeOff, Lock, Trash2, Unlock } from "lucide-react";
import { useRef, useState } from "react";
import type { ChartDrawingData } from "../services/chartAnalysisService";
import {
  useChartAnalysisStore,
  type ChartDrawingItem,
} from "../stores/useChartAnalysisStore";
import { useTerminalStore } from "../stores/useTerminalStore";

export interface ChartCoordinateContext {
  minPrice: number;
  maxPrice: number;
  minTime: number;
  maxTime: number;
  candleCount: number;
  precision: number;
}

interface DrawingOverlayProps {
  priceContext?: ChartCoordinateContext;
  onCreateDrawing?: (drawingType: string, data: ChartDrawingData) => void;
  onUpdateDrawing?: (item: ChartDrawingItem) => void;
  onDuplicateDrawing?: (item: ChartDrawingItem) => void;
  onDeleteDrawing?: (item: ChartDrawingItem) => void;
}

export const ALL_FIB_LEVELS = [0, 0.236, 0.382, 0.5, 0.618, 0.786, 1];

type DragMode =
  | { kind: "create"; x1: number; y1: number; x2: number; y2: number; points: { x: number; y: number }[] }
  | { kind: "move"; item: ChartDrawingItem; startX: number; startY: number; latestData: ChartDrawingData }
  | { kind: "resize-p1"; item: ChartDrawingItem; latestData: ChartDrawingData }
  | { kind: "resize-p2"; item: ChartDrawingItem; latestData: ChartDrawingData };

function formatDuration(seconds: number): string {
  const abs = Math.max(0, Math.round(seconds));
  if (abs < 60) return `${abs}s`;
  if (abs < 3600) return `${Math.round(abs / 60)}m`;
  if (abs < 86400) return `${(abs / 3600).toFixed(1)}h`;
  return `${(abs / 86400).toFixed(1)}d`;
}

export function DrawingOverlay({
  priceContext,
  onCreateDrawing,
  onUpdateDrawing,
  onDuplicateDrawing,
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
    duplicateDrawingLocal,
    deleteDrawingLocal,
  } = useChartAnalysisStore();

  const [drag, setDrag] = useState<DragMode | null>(null);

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

  const priceAtNormY = (y: number): number | null => {
    if (!priceContext || priceContext.maxPrice <= priceContext.minPrice) return null;
    const span = priceContext.maxPrice - priceContext.minPrice;
    return priceContext.maxPrice - y * span;
  };

  const handlePointerDown = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!isDrawingMode) {
      if (e.target === svgRef.current) {
        setSelectedDrawingId(null);
      }
      return;
    }
    const { x, y } = toNormCoords(e.clientX, e.clientY);
    setDrag({ kind: "create", x1: x, y1: y, x2: x, y2: y, points: [{ x, y }] });
  };

  const handlePointerMove = (e: React.PointerEvent<SVGSVGElement>) => {
    if (!drag) return;
    const { x, y } = toNormCoords(e.clientX, e.clientY);

    if (drag.kind === "create") {
      setDrag({
        ...drag,
        x2: x,
        y2: y,
        points:
          activeDrawingTool === "freehand"
            ? [...drag.points, { x, y }]
            : drag.points,
      });
    } else if (drag.kind === "move") {
      if (drag.item.data.locked) return;
      const dx = x - drag.startX;
      const dy = y - drag.startY;
      const orig = drag.item.data;
      const nextData: ChartDrawingData = {
        ...orig,
        x1: Math.max(0, Math.min(1, orig.x1 + dx)),
        y1: Math.max(0, Math.min(1, orig.y1 + dy)),
        x2: Math.max(0, Math.min(1, orig.x2 + dx)),
        y2: Math.max(0, Math.min(1, orig.y2 + dy)),
        points: orig.points?.map((p) => ({
          x: Math.max(0, Math.min(1, p.x + dx)),
          y: Math.max(0, Math.min(1, p.y + dy)),
        })),
      };
      setDrag({ ...drag, latestData: nextData });
      updateDrawingLocal(drag.item.localId, nextData);
    } else if (drag.kind === "resize-p1") {
      if (drag.item.data.locked) return;
      const nextData: ChartDrawingData = { ...drag.item.data, x1: x, y1: y };
      setDrag({ ...drag, latestData: nextData });
      updateDrawingLocal(drag.item.localId, nextData);
    } else if (drag.kind === "resize-p2") {
      if (drag.item.data.locked) return;
      const nextData: ChartDrawingData = { ...drag.item.data, x2: x, y2: y };
      setDrag({ ...drag, latestData: nextData });
      updateDrawingLocal(drag.item.localId, nextData);
    }
  };

  const handlePointerUp = () => {
    if (!drag) return;
    if (drag.kind === "create") {
      const data: ChartDrawingData = {
        x1: drag.x1,
        y1: drag.y1,
        x2: drag.x2,
        y2: drag.y2,
        points: activeDrawingTool === "freehand" ? drag.points : undefined,
        channelOffsetY:
          activeDrawingTool === "parallel_channel" || activeDrawingTool === "price_channel"
            ? 0.08
            : undefined,
        color: "#c8ff29",
        lineWidth: 2,
        lineStyle: "solid",
        fillOpacity: 0.12,
        fibLevels:
          activeDrawingTool === "fib_retracement" ||
          activeDrawingTool === "fib_extension"
            ? ALL_FIB_LEVELS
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
      setActiveDrawingTool("cursor");
    } else {
      onUpdateDrawing?.({ ...drag.item, data: drag.latestData });
    }
    setDrag(null);
  };

  const selected = drawings.find((d) => d.localId === selectedDrawingId) ?? null;

  const getMeasurementLabel = (type: string, d: ChartDrawingData): string | null => {
    const p1 = priceAtNormY(d.y1);
    const p2 = priceAtNormY(d.y2);
    const prec = priceContext?.precision ?? 2;

    if (type === "candle_count") {
      const count = priceContext
        ? Math.max(1, Math.round(Math.abs(d.x2 - d.x1) * priceContext.candleCount))
        : Math.round(Math.abs(d.x2 - d.x1) * 100);
      return `${count} bars`;
    }
    if (type === "time_range") {
      const span = priceContext ? Math.abs(d.x2 - d.x1) * (priceContext.maxTime - priceContext.minTime) : 0;
      return priceContext ? formatDuration(span) : `${Math.round(Math.abs(d.x2 - d.x1) * 100)}% T`;
    }
    if (p1 !== null && p2 !== null) {
      const diff = p2 - p1;
      const pct = p1 !== 0 ? (diff / p1) * 100 : 0;
      if (type === "price_pct_diff") {
        return `${diff >= 0 ? "+" : ""}${diff.toFixed(prec)} (${pct >= 0 ? "+" : ""}${pct.toFixed(2)}%)`;
      }
      if (type === "price_range") {
        return `${diff >= 0 ? "+" : ""}${diff.toFixed(prec)}`;
      }
    }
    return null;
  };

  const renderShape = (
    item: ChartDrawingItem | null,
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

    const onBodyPointerDown = (ev: React.PointerEvent) => {
      if (isDrawingMode || !item) return;
      ev.stopPropagation();
      setSelectedDrawingId(key);
      if (d.locked) return;
      const { x, y } = toNormCoords(ev.clientX, ev.clientY);
      setDrag({ kind: "move", item, startX: x, startY: y, latestData: d });
    };

    switch (type) {
      case "horizontal_line": {
        const lvlPrice = priceAtNormY(d.y1);
        return (
          <g key={key} onClick={onSelect} onPointerDown={onBodyPointerDown} className="pointer-events-auto cursor-move">
            <line
              x1="0%"
              y1={y1}
              x2="100%"
              y2={y1}
              stroke={stroke}
              strokeWidth={d.lineWidth}
              strokeDasharray={dash}
            />
            {lvlPrice !== null && (
              <text x="98%" y={y1} dy="-4" textAnchor="end" fill={stroke} fontSize="10">
                {lvlPrice.toFixed(priceContext?.precision ?? 2)}
              </text>
            )}
          </g>
        );
      }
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
            onPointerDown={onBodyPointerDown}
            className="pointer-events-auto cursor-move"
          />
        );
      case "freehand": {
        const pts = (d.points ?? [{ x: d.x1, y: d.y1 }, { x: d.x2, y: d.y2 }])
          .map((p) => `${(p.x * 100).toFixed(2)},${(p.y * 100).toFixed(2)}`)
          .join(" ");
        return (
          <svg
            key={key}
            viewBox="0 0 100 100"
            preserveAspectRatio="none"
            className="pointer-events-auto h-full w-full overflow-visible"
            onClick={onSelect}
            onPointerDown={onBodyPointerDown}
          >
            <polyline
              points={pts}
              fill="none"
              stroke={stroke}
              strokeWidth={d.lineWidth * 0.35}
              strokeDasharray={dash}
              vectorEffect="non-scaling-stroke"
            />
          </svg>
        );
      }
      case "parallel_channel":
      case "price_channel": {
        const off = d.channelOffsetY ?? 0.08;
        const cy1 = `${Math.max(0, Math.min(1, d.y1 + off)) * 100}%`;
        const cy2 = `${Math.max(0, Math.min(1, d.y2 + off)) * 100}%`;
        return (
          <g key={key} onClick={onSelect} onPointerDown={onBodyPointerDown} className="pointer-events-auto cursor-move">
            <line x1={x1} y1={y1} x2={x2} y2={y2} stroke={stroke} strokeWidth={d.lineWidth} strokeDasharray={dash} />
            <line x1={x1} y1={cy1} x2={x2} y2={cy2} stroke={stroke} strokeWidth={d.lineWidth} strokeDasharray={dash} />
          </g>
        );
      }
      case "extended_line":
      case "ray": {
        const dx = d.x2 - d.x1;
        const dy = d.y2 - d.y1;
        const scale = 10;
        const ex1 = type === "extended_line" ? `${(d.x1 - dx * scale) * 100}%` : x1;
        const ey1 = type === "extended_line" ? `${(d.y1 - dy * scale) * 100}%` : y1;
        const ex2 = `${(d.x1 + dx * scale) * 100}%`;
        const ey2 = `${(d.y1 + dy * scale) * 100}%`;
        return (
          <line
            key={key}
            x1={ex1}
            y1={ey1}
            x2={ex2}
            y2={ey2}
            stroke={stroke}
            strokeWidth={d.lineWidth}
            strokeDasharray={dash}
            onClick={onSelect}
            onPointerDown={onBodyPointerDown}
            className="pointer-events-auto cursor-move"
          />
        );
      }
      case "rectangle":
      case "price_range":
      case "time_range":
      case "candle_count":
      case "price_pct_diff": {
        const rx = `${Math.min(d.x1, d.x2) * 100}%`;
        const ry = `${Math.min(d.y1, d.y2) * 100}%`;
        const rw = `${Math.abs(d.x2 - d.x1) * 100}%`;
        const rh = `${Math.abs(d.y2 - d.y1) * 100}%`;
        const measureLabel = getMeasurementLabel(type, d);
        return (
          <g key={key} onClick={onSelect} onPointerDown={onBodyPointerDown} className="pointer-events-auto cursor-move">
            <rect
              x={rx}
              y={ry}
              width={rw}
              height={rh}
              stroke={stroke}
              strokeWidth={d.lineWidth}
              strokeDasharray={dash}
              fill={d.color}
              fillOpacity={d.fillOpacity ?? 0.12}
            />
            {measureLabel && (
              <text x={rx} y={ry} dy="-4" fill={stroke} fontSize="10" fontWeight="600">
                {measureLabel}
              </text>
            )}
          </g>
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
            onPointerDown={onBodyPointerDown}
            className="pointer-events-auto cursor-move"
          />
        );
      }
      case "fib_retracement":
      case "fib_extension": {
        const levels = d.fibLevels ?? ALL_FIB_LEVELS;
        const dy = d.y2 - d.y1;
        return (
          <g key={key} onClick={onSelect} onPointerDown={onBodyPointerDown} className="pointer-events-auto cursor-move">
            {levels.map((lvl) => {
              const normY = d.y1 + dy * lvl;
              const ly = `${normY * 100}%`;
              const priceVal = priceAtNormY(normY);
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
                  <text x={x1} y={ly} fill={d.color} fontSize="10" dy="-3">
                    {(lvl * 100).toFixed(1)}%
                    {priceVal !== null ? ` (${priceVal.toFixed(priceContext?.precision ?? 2)})` : ""}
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
            onPointerDown={onBodyPointerDown}
            className="pointer-events-auto cursor-move"
          >
            {d.text ?? "Annotation"}
          </text>
        );
      default:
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
            onPointerDown={onBodyPointerDown}
            className="pointer-events-auto cursor-move"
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
            item,
            item.drawingType,
            item.data,
            item.localId,
            item.localId === selectedDrawingId
          )
        )}
        {selected && !selected.data.locked && !selected.data.hidden && (
          <g className="pointer-events-auto">
            <circle
              data-testid="handle-p1"
              cx={`${selected.data.x1 * 100}%`}
              cy={`${selected.data.y1 * 100}%`}
              r="5"
              fill="#D6A94F"
              stroke="#050505"
              strokeWidth="1.5"
              className="cursor-nwse-resize"
              onPointerDown={(e) => {
                e.stopPropagation();
                setDrag({ kind: "resize-p1", item: selected, latestData: selected.data });
              }}
            />
            <circle
              data-testid="handle-p2"
              cx={`${selected.data.x2 * 100}%`}
              cy={`${selected.data.y2 * 100}%`}
              r="5"
              fill="#D6A94F"
              stroke="#050505"
              strokeWidth="1.5"
              className="cursor-nwse-resize"
              onPointerDown={(e) => {
                e.stopPropagation();
                setDrag({ kind: "resize-p2", item: selected, latestData: selected.data });
              }}
            />
          </g>
        )}
        {drag?.kind === "create" &&
          renderShape(
            null,
            activeDrawingTool,
            {
              x1: drag.x1,
              y1: drag.y1,
              x2: drag.x2,
              y2: drag.y2,
              points: drag.points,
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
          className="absolute left-3 top-3 z-20 flex flex-wrap items-center gap-2 rounded-lg border border-borderSubtle bg-surface/95 px-2.5 py-1.5 text-xs shadow-xl backdrop-blur-sm"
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

          <select
            aria-label="Drawing line width"
            value={selected.data.lineWidth}
            disabled={selected.data.locked}
            onChange={(e) => {
              const nextData = { ...selected.data, lineWidth: Number(e.target.value) };
              updateDrawingLocal(selected.localId, nextData);
              onUpdateDrawing?.({ ...selected, data: nextData });
            }}
            className="rounded border border-borderSubtle bg-canvas px-1.5 py-0.5 text-[11px] text-white"
          >
            {[1, 2, 3, 4, 5].map((w) => (
              <option key={w} value={w}>
                {w}px
              </option>
            ))}
          </select>

          <select
            aria-label="Drawing line style"
            value={selected.data.lineStyle}
            disabled={selected.data.locked}
            onChange={(e) => {
              const nextData = {
                ...selected.data,
                lineStyle: e.target.value as "solid" | "dashed" | "dotted",
              };
              updateDrawingLocal(selected.localId, nextData);
              onUpdateDrawing?.({ ...selected, data: nextData });
            }}
            className="rounded border border-borderSubtle bg-canvas px-1.5 py-0.5 text-[11px] text-white"
          >
            <option value="solid">Solid</option>
            <option value="dashed">Dashed</option>
            <option value="dotted">Dotted</option>
          </select>

          {selected.drawingType === "text" && (
            <input
              type="text"
              aria-label="Annotation text"
              value={selected.data.text ?? ""}
              disabled={selected.data.locked}
              onChange={(e) => {
                const nextData = { ...selected.data, text: e.target.value };
                updateDrawingLocal(selected.localId, nextData);
                onUpdateDrawing?.({ ...selected, data: nextData });
              }}
              className="w-28 rounded border border-borderSubtle bg-canvas px-2 py-0.5 text-[11px] text-white"
            />
          )}

          {(selected.drawingType === "fib_retracement" ||
            selected.drawingType === "fib_extension") && (
            <div className="flex flex-wrap items-center gap-1 border-l border-borderSubtle pl-2">
              {ALL_FIB_LEVELS.map((lvl) => {
                const active = (selected.data.fibLevels ?? ALL_FIB_LEVELS).includes(lvl);
                return (
                  <button
                    key={lvl}
                    type="button"
                    disabled={selected.data.locked}
                    onClick={() => {
                      const current = selected.data.fibLevels ?? ALL_FIB_LEVELS;
                      const nextLevels = active
                        ? current.filter((x) => x !== lvl)
                        : [...current, lvl].sort((a, b) => a - b);
                      const nextData = { ...selected.data, fibLevels: nextLevels };
                      updateDrawingLocal(selected.localId, nextData);
                      onUpdateDrawing?.({ ...selected, data: nextData });
                    }}
                    className={`rounded px-1.5 py-0.5 font-mono text-[10px] ${
                      active ? "bg-gold/25 text-champagne" : "bg-canvas text-slate-500"
                    }`}
                  >
                    {(lvl * 100).toFixed(1)}%
                  </button>
                );
              })}
            </div>
          )}

          <button
            type="button"
            aria-label="Duplicate drawing"
            onClick={() => {
              const dup = duplicateDrawingLocal(selected.localId);
              if (dup) onDuplicateDrawing?.(dup);
            }}
            className="rounded p-1 text-slate-300 hover:bg-elevated"
          >
            <Copy className="h-3.5 w-3.5" />
          </button>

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
