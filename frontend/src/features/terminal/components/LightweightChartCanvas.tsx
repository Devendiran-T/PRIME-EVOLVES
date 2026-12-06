import {
  ColorType,
  CrosshairMode,
  LineStyle,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";
import { useEffect, useMemo, useRef } from "react";
import type { CandleItem } from "../../../services/marketService";
import type { ChartType } from "../types/terminal";
import { toHeikinAshi, type NumericCandle } from "../utils/heikinAshi";
import type { IndicatorCalculationResult } from "../utils/indicatorEngine";

interface LightweightChartCanvasProps {
  candles: CandleItem[];
  chartType: ChartType;
  crosshairEnabled: boolean;
  zoomLevel: number;
  overlayResults?: IndicatorCalculationResult[];
}

export function LightweightChartCanvas({
  candles,
  chartType,
  crosshairEnabled,
  zoomLevel,
  overlayResults = [],
}: LightweightChartCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick" | "Line" | "Bar"> | null>(
    null
  );
  const overlaySeriesRef = useRef<ISeriesApi<"Line">[]>([]);

  const numericCandles: NumericCandle[] = useMemo(() => {
    const parsed = candles
      .map((c) => ({
        time: Math.floor(new Date(c.time).getTime() / 1000),
        open: Number(c.open),
        high: Number(c.high),
        low: Number(c.low),
        close: Number(c.close),
      }))
      .filter(
        (c) =>
          Number.isFinite(c.time) &&
          Number.isFinite(c.open) &&
          Number.isFinite(c.high) &&
          Number.isFinite(c.low) &&
          Number.isFinite(c.close)
      )
      .sort((a, b) => a.time - b.time);

    return chartType === "heikin_ashi" ? toHeikinAshi(parsed) : parsed;
  }, [candles, chartType]);

  useEffect(() => {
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
      crosshair: {
        mode: crosshairEnabled ? CrosshairMode.Normal : CrosshairMode.Hidden,
      },
      timeScale: {
        borderColor: "#1f242f",
        timeVisible: true,
        secondsVisible: false,
      },
      rightPriceScale: {
        borderColor: "#1f242f",
      },
      width: el.clientWidth || 600,
      height: el.clientHeight || 340,
    });

    chartRef.current = chart;

    const resizeObserver = new ResizeObserver((entries) => {
      for (const entry of entries) {
        const { width, height } = entry.contentRect;
        if (width > 0 && height > 0) {
          chart.applyOptions({ width, height });
        }
      }
    });
    resizeObserver.observe(el);

    return () => {
      resizeObserver.disconnect();
      chart.remove();
      chartRef.current = null;
      seriesRef.current = null;
      overlaySeriesRef.current = [];
    };
  }, [crosshairEnabled]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;

    if (seriesRef.current) {
      chart.removeSeries(seriesRef.current);
      seriesRef.current = null;
    }

    if (chartType === "line") {
      const lineSeries = chart.addLineSeries({
        color: "#c8ff29",
        lineWidth: 2,
      });
      lineSeries.setData(
        numericCandles.map((c) => ({
          time: c.time as UTCTimestamp,
          value: c.close,
        }))
      );
      seriesRef.current = lineSeries;
    } else if (chartType === "bar") {
      const barSeries = chart.addBarSeries({
        upColor: "#10b981",
        downColor: "#ef4444",
      });
      barSeries.setData(
        numericCandles.map((c) => ({
          time: c.time as UTCTimestamp,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        }))
      );
      seriesRef.current = barSeries;
    } else {
      const candleSeries = chart.addCandlestickSeries({
        upColor: "#10b981",
        downColor: "#ef4444",
        borderUpColor: "#10b981",
        borderDownColor: "#ef4444",
        wickUpColor: "#10b981",
        wickDownColor: "#ef4444",
      });
      candleSeries.setData(
        numericCandles.map((c) => ({
          time: c.time as UTCTimestamp,
          open: c.open,
          high: c.high,
          low: c.low,
          close: c.close,
        }))
      );
      seriesRef.current = candleSeries;
    }

    chart.timeScale().fitContent();
  }, [chartType, numericCandles]);

  // Render overlay indicator series
  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;

    for (const s of overlaySeriesRef.current) {
      chart.removeSeries(s);
    }
    overlaySeriesRef.current = [];

    for (const res of overlayResults) {
      if (res.volumeUnavailable || res.insufficientData) continue;
      for (const s of res.series) {
        const lineStyle =
          s.lineStyle === "dashed"
            ? LineStyle.Dashed
            : s.lineStyle === "dotted"
            ? LineStyle.Dotted
            : LineStyle.Solid;
        const line = chart.addLineSeries({
          color: s.color,
          lineWidth: (s.lineWidth ?? 2) as 1 | 2 | 3 | 4,
          lineStyle,
        });
        line.setData(
          s.points.map((p) => ({
            time: p.time as UTCTimestamp,
            value: p.value,
          }))
        );
        overlaySeriesRef.current.push(line);
      }
    }
  }, [overlayResults]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const barSpacing = Math.max(3, Math.round((zoomLevel / 100) * 8));
    chart.timeScale().applyOptions({ barSpacing });
  }, [zoomLevel]);

  return (
    <div
      ref={containerRef}
      data-testid="lightweight-chart-canvas"
      className="h-full min-h-[320px] w-full"
    />
  );
}
