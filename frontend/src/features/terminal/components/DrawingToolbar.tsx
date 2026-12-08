import {
  ArrowUpRight,
  Circle,
  Clock,
  Columns,
  Crosshair,
  Hash,
  Minus,
  MousePointer,
  MoveDiagonal2,
  Pen,
  PenLine,
  Percent,
  Ruler,
  SeparatorVertical,
  Square,
  TrendingUp,
  Type,
} from "lucide-react";
import { useTerminalStore } from "../stores/useTerminalStore";
import { DRAWING_TOOLS } from "../utils/drawingTools";

const TOOL_ICONS: Record<string, typeof MousePointer> = {
  cursor: MousePointer,
  crosshair: Crosshair,
  trendline: TrendingUp,
  horizontal_line: Minus,
  vertical_line: SeparatorVertical,
  ray: ArrowUpRight,
  extended_line: MoveDiagonal2,
  parallel_channel: Columns,
  price_channel: Columns,
  fib_retracement: PenLine,
  fib_extension: PenLine,
  rectangle: Square,
  circle: Circle,
  freehand: Pen,
  arrow: ArrowUpRight,
  text: Type,
  price_range: Ruler,
  time_range: Clock,
  price_pct_diff: Percent,
  candle_count: Hash,
};

export function DrawingToolbar() {
  const { drawingToolbarOpen, activeDrawingTool, setActiveDrawingTool } =
    useTerminalStore();

  if (!drawingToolbarOpen) return null;

  return (
    <aside
      aria-label="Drawing toolbar"
      className="flex max-h-full w-11 shrink-0 flex-col items-center gap-1 overflow-y-auto border-r border-borderSubtle bg-surface py-2"
    >
      {DRAWING_TOOLS.map((tool) => {
        const Icon = TOOL_ICONS[tool.id] ?? PenLine;
        const active = activeDrawingTool === tool.id;
        return (
          <button
            key={tool.id}
            type="button"
            title={tool.label}
            aria-label={tool.label}
            aria-pressed={active}
            onClick={() => setActiveDrawingTool(tool.id)}
            className={`flex h-7 w-7 shrink-0 items-center justify-center rounded-md transition-colors sm:h-8 sm:w-8 ${
              active
                ? "bg-accent text-slate-950"
                : "text-slate-400 hover:bg-elevated hover:text-white"
            }`}
          >
            <Icon className="h-3.5 w-3.5" />
          </button>
        );
      })}
    </aside>
  );
}
