import {
  ColorType,
  CrosshairMode,
  LineStyle,
  createChart,
  type IChartApi,
  type UTCTimestamp,
} from "lightweight-charts";
import { ChevronDown, ChevronUp, Settings2, X } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import type { IndicatorCalculationResult } from "../utils/indicatorEngine";

interface OscillatorPaneProps {
  title: string;
  result: IndicatorCalculationResult;
  onOpenSettings: () => void;
  onRemove: () => void;
}

export function OscillatorPane({
  title,
  result,
  onOpenSettings,
  onRemove,
}: OscillatorPaneProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const [collapsed, setCollapsed] = useState(false);

  useEffect(() => {
    if (collapsed || result.volumeUnavailable || result.insufficientData) return;
    const el = containerRef.current;
    if (!el) return;

    const chart = createChart(el, {
      layout: {
        background: { type: ColorType.Solid, color: "#050608" },
        textColor: "#94a3b8",
      },
      grid: {
        vertLines: { color: "#141821" },
        horzLines: { color: "#141821" },
      },
      crosshair: { mode: CrosshairMode.Normal },
      timeScale: { borderColor: "#1f242f", timeVisible: true },
      rightPriceScale: { borderColor: "#1f242f" },
      width: el.clientWidth || 600,
      height: 115,
    });
    chartRef.current = chart;

    let primarySeriesCreated = false;
    for (const s of result.series) {
      if (s.seriesType === "histogram") {
        const hist = chart.addHistogramSeries({ color: s.color });
        hist.setData(
          s.points.map((p) => ({
            time: p.time as UTCTimestamp,
            value: p.value,
            color: p.value >= 0 ? "#10b981" : "#ef4444",
          }))
        );
      } else {
        const line = chart.addLineSeries({
          color: s.color,
          lineWidth: (s.lineWidth ?? 2) as 1 | 2 | 3 | 4,
        });
        line.setData(
          s.points.map((p) => ({
            time: p.time as UTCTimestamp,
            value: p.value,
          }))
        );
        if (!primarySeriesCreated && result.referenceLines?.length) {
          for (const ref of result.referenceLines) {
            line.createPriceLine({
              price: ref.value,
              color: ref.color,
              lineWidth: 1,
              lineStyle: LineStyle.Dashed,
              axisLabelVisible: true,
              title: ref.label ?? "",
            });
          }
          primarySeriesCreated = true;
        }
      }
    }
    chart.timeScale().fitContent();

    const observer = new ResizeObserver((entries) => {
      for (const entry of entries) {
        if (entry.contentRect.width > 0) {
          chart.applyOptions({ width: entry.contentRect.width });
        }
      }
    });
    observer.observe(el);

    return () => {
      observer.disconnect();
      chart.remove();
      chartRef.current = null;
    };
  }, [collapsed, result]);

  const latestValues = result.series
    .map((s) => {
      const last = s.points[s.points.length - 1];
      return last ? `${s.label}: ${last.value.toFixed(2)}` : null;
    })
    .filter((v): v is string => Boolean(v));

  return (
    <div className="border-t border-borderSubtle bg-canvas">
      <div className="flex flex-wrap items-center justify-between gap-2 bg-surface/60 px-3 py-1 text-[11px]">
        <div className="flex flex-wrap items-center gap-2">
          <span className="font-mono font-semibold text-slate-200">{title}</span>
          {latestValues.length > 0 && (
            <span className="font-mono text-[10px] text-champagne">
              {latestValues.join(" · ")}
            </span>
          )}
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={onOpenSettings}
            aria-label={`Configure ${title}`}
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
          >
            <Settings2 className="h-3 w-3" />
          </button>
          <button
            type="button"
            onClick={() => setCollapsed((v) => !v)}
            aria-label={collapsed ? `Expand ${title}` : `Collapse ${title}`}
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-white"
          >
            {collapsed ? (
              <ChevronUp className="h-3 w-3" />
            ) : (
              <ChevronDown className="h-3 w-3" />
            )}
          </button>
          <button
            type="button"
            onClick={onRemove}
            aria-label={`Remove ${title}`}
            className="rounded p-1 text-slate-400 hover:bg-elevated hover:text-rose-400"
          >
            <X className="h-3 w-3" />
          </button>
        </div>
      </div>

      {!collapsed && (
        <div className="px-2 py-1">
          {result.volumeUnavailable ? (
            <p className="py-4 text-center text-[11px] text-amber-300">
              Volume data is unavailable from this provider. Artificial volume is
              never generated.
            </p>
          ) : result.insufficientData ? (
            <p className="py-4 text-center text-[11px] text-slate-500">
              Insufficient historical candles for {title}.
            </p>
          ) : (
            <div ref={containerRef} className="h-[115px] w-full" />
          )}
        </div>
      )}
    </div>
  );
}
