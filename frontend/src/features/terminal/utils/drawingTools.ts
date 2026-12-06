import type { DrawingToolDefinition } from "../types/terminal";

export const DRAWING_TOOLS: DrawingToolDefinition[] = [
  { id: "cursor", label: "Cursor", group: "navigation" },
  { id: "crosshair", label: "Crosshair", group: "navigation" },
  { id: "trendline", label: "Trendline", group: "lines" },
  { id: "horizontal_line", label: "Horizontal Line", group: "lines" },
  { id: "vertical_line", label: "Vertical Line", group: "lines" },
  { id: "ray", label: "Ray", group: "lines" },
  { id: "parallel_channel", label: "Parallel Channel", group: "lines" },
  { id: "fib_retracement", label: "Fibonacci Retracement", group: "fibonacci" },
  { id: "fib_extension", label: "Fibonacci Extension", group: "fibonacci" },
  { id: "rectangle", label: "Rectangle", group: "shapes" },
  { id: "circle", label: "Circle", group: "shapes" },
  { id: "arrow", label: "Arrow", group: "annotations" },
  { id: "text", label: "Text Annotation", group: "annotations" },
  { id: "price_range", label: "Price Range", group: "annotations" },
];
