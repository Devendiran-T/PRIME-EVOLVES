import {
  ArrowUpRight,
  Circle,
  Columns,
  Crosshair,
  Minus,
  MousePointer,
  PenLine,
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
  parallel_channel: Columns,
  fib_retracement: PenLine,
  fib_extension: PenLine,
  rectangle: Square,
  circle: Circle,
  arrow: ArrowUpRight,
  text: Type,
  price_range: Ruler,
};

export function DrawingToolbar() {
  const { drawingToolbarOpen, activeDrawingTool, setActiveDrawingTool } =
    useTerminalStore();

  if (!drawingToolbarOpen) return null;

  return (
    <aside
      aria-label="Drawing toolbar"
      className="hidden w-11 shrink-0 flex-col items-center gap-1 overflow-y-auto border-r border-borderSubtle bg-surface py-2 sm:flex"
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
            className={`flex h-8 w-8 items-center justify-center rounded-md transition-colors ${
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
