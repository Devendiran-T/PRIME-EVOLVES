import type { DrawingToolDefinition } from "../types/terminal";

export const DRAWING_TOOLS: DrawingToolDefinition[] = [
  { id: "cursor", label: "Cursor", group: "navigation" },
  { id: "crosshair", label: "Crosshair", group: "navigation" },
  { id: "trendline", label: "Trendline", group: "lines" },
  { id: "horizontal_line", label: "Horizontal Line", group: "lines" },
  { id: "vertical_line", label: "Vertical Line", group: "lines" },
  { id: "ray", label: "Ray", group: "lines" },
  { id: "extended_line", label: "Extended Line", group: "lines" },
  { id: "parallel_channel", label: "Parallel Channel", group: "lines" },
  { id: "price_channel", label: "Price Channel", group: "lines" },
  { id: "fib_retracement", label: "Fibonacci Retracement", group: "fibonacci" },
  { id: "fib_extension", label: "Fibonacci Extension", group: "fibonacci" },
  { id: "rectangle", label: "Rectangle", group: "shapes" },
  { id: "circle", label: "Circle", group: "shapes" },
  { id: "freehand", label: "Brush / Freehand", group: "shapes" },
  { id: "arrow", label: "Arrow", group: "annotations" },
  { id: "text", label: "Text Annotation", group: "annotations" },
  { id: "price_range", label: "Price Range", group: "annotations" },
  { id: "time_range", label: "Time Range", group: "annotations" },
  { id: "price_pct_diff", label: "Price & % Difference", group: "annotations" },
  { id: "candle_count", label: "Candle Count", group: "annotations" },
];
