import type { ChartType } from "../types/terminal";

interface ChartTypeSelectorProps {
  value: ChartType;
  onChange: (type: ChartType) => void;
}

const CHART_TYPES: { id: ChartType; label: string }[] = [
  { id: "candlestick", label: "Candlestick" },
  { id: "line", label: "Line" },
  { id: "area", label: "Area" },
  { id: "bar", label: "Bar" },
  { id: "heikin_ashi", label: "Heikin Ashi" },
];

export function ChartTypeSelector({ value, onChange }: ChartTypeSelectorProps) {
  return (
    <select
      aria-label="Chart type"
      value={value}
      onChange={(e) => onChange(e.target.value as ChartType)}
      className="rounded-md border border-borderSubtle bg-canvas px-2.5 py-1 text-xs font-medium text-slate-200 focus:border-accent focus:outline-none"
    >
      {CHART_TYPES.map((ct) => (
        <option key={ct.id} value={ct.id}>
          {ct.label}
        </option>
      ))}
    </select>
  );
}
