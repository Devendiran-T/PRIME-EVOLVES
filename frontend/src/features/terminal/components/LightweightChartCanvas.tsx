import {
  ColorType,
  CrosshairMode,
  LineStyle,
  createChart,
  type IChartApi,
  type ISeriesApi,
  type UTCTimestamp,
} from "lightweight-charts";
import { memo, useEffect, useMemo, useRef } from "react";
import type { CandleItem } from "../../../services/marketService";
import type { ChartAppearancePreferences, ChartType } from "../types/terminal";
import { toHeikinAshi, type NumericCandle } from "../utils/heikinAshi";
import type { IndicatorCalculationResult } from "../utils/indicatorEngine";

export interface HoverCandleReadout {
  timeText: string;
  open: number;
  high: number;
  low: number;
  close: number;
}

export interface TradeChartMarker {
  time: number;
  direction: "CALL" | "PUT";
  label: string;
}

export interface AnalysisPriceOverlay {
  price: number;
  color: string;
  title: string;
  lineStyle?: "solid" | "dashed" | "dotted";
}

interface LightweightChartCanvasProps {
  candles: CandleItem[];
  liveCandle?: NumericCandle | null;
  chartType: ChartType;
  crosshairEnabled: boolean;
  zoomLevel: number;
  resetNonce?: number;
  preferences?: ChartAppearancePreferences;
  overlayResults?: IndicatorCalculationResult[];
  tradeMarkers?: TradeChartMarker[];
  analysisOverlays?: AnalysisPriceOverlay[];
  onHoverCandle?: (info: HoverCandleReadout | null) => void;
}

const DEFAULT_PREFS: ChartAppearancePreferences = {
  displayTimezone: "Asia/Kolkata",
  showGrid: true,
  showPriceScale: true,
  showTimeScale: true,
  showLastPriceLine: true,
  upColor: "#20C997",
  downColor: "#F05D5E",
  backgroundColor: "#050505",
};

export function formatUnixInTimezone(unixSeconds: number, timezone: string): string {
  const date = new Date(unixSeconds * 1000);
  try {
    const opts: Intl.DateTimeFormatOptions = {
      month: "short",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
      hour12: false,
      ...(timezone && timezone !== "LOCAL" ? { timeZone: timezone } : {}),
    };
    return new Intl.DateTimeFormat("en-US", opts).format(date);
  } catch {
    return date.toISOString().slice(11, 16);
  }
}

export const LightweightChartCanvas = memo(function LightweightChartCanvas({
  candles,
  liveCandle = null,
  chartType,
  crosshairEnabled,
  zoomLevel,
  resetNonce = 0,
  preferences = DEFAULT_PREFS,
  overlayResults = [],
  tradeMarkers = [],
  analysisOverlays = [],
  onHoverCandle,
}: LightweightChartCanvasProps) {
  const containerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);
  const seriesRef = useRef<ISeriesApi<"Candlestick" | "Line" | "Area" | "Bar"> | null>(
    null
  );
  const overlaySeriesRef = useRef<ISeriesApi<"Line">[]>([]);
  const analysisPriceLinesRef = useRef<ReturnType<ISeriesApi<"Candlestick">["createPriceLine"]>[]>([]);
  const lastCandleTimeRef = useRef<number>(0);
  const onHoverRef = useRef(onHoverCandle);
  onHoverRef.current = onHoverCandle;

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

  const candleLookup = useMemo(() => {
    const map = new Map<number, NumericCandle>();
    for (const c of numericCandles) {
      map.set(c.time, c);
    }
    if (liveCandle) {
      map.set(liveCandle.time, liveCandle);
    }
    return map;
  }, [numericCandles, liveCandle]);

  const lookupRef = useRef(candleLookup);
  lookupRef.current = candleLookup;

  useEffect(() => {
    const el = containerRef.current;
    if (!el) return;

    const tz = preferences.displayTimezone || "UTC";
    const chart = createChart(el, {
      layout: {
        background: {
          type: ColorType.Solid,
          color: preferences.backgroundColor || "#050505",
        },
        textColor: "#94a3b8",
      },
      grid: {
        vertLines: {
          color: "#141821",
          visible: preferences.showGrid,
        },
        horzLines: {
          color: "#141821",
          visible: preferences.showGrid,
        },
      },
      crosshair: {
        mode: crosshairEnabled ? CrosshairMode.Normal : CrosshairMode.Hidden,
      },
      localization: {
        timeFormatter: (time: number) => formatUnixInTimezone(Number(time), tz),
      },
      timeScale: {
        borderColor: "#1f242f",
        timeVisible: true,
        secondsVisible: false,
        visible: preferences.showTimeScale,
        tickMarkFormatter: (time: number) => formatUnixInTimezone(Number(time), tz),
      },
      rightPriceScale: {
        borderColor: "#1f242f",
        visible: preferences.showPriceScale,
      },
      width: el.clientWidth || 600,
      height: el.clientHeight || 340,
    });

    chartRef.current = chart;

    chart.subscribeCrosshairMove((param) => {
      if (!onHoverRef.current) return;
      if (!param.time) {
        onHoverRef.current(null);
        return;
      }
      const unixSec = Number(param.time);
      const found = lookupRef.current.get(unixSec);
      if (!found) {
        onHoverRef.current(null);
        return;
      }
      onHoverRef.current({
        timeText: formatUnixInTimezone(unixSec, tz),
        open: found.open,
        high: found.high,
        low: found.low,
        close: found.close,
      });
    });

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
  }, [crosshairEnabled, preferences]);

  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    try {
      const sorted = [...tradeMarkers]
        .filter((m) => Number.isFinite(m.time))
        .sort((a, b) => a.time - b.time)
        .map((m) => ({
          time: m.time as UTCTimestamp,
          position: (m.direction === "CALL" ? "belowBar" : "aboveBar") as "belowBar" | "aboveBar",
          color: m.direction === "CALL" ? "#20C997" : "#F05D5E",
          shape: (m.direction === "CALL" ? "arrowUp" : "arrowDown") as "arrowUp" | "arrowDown",
          text: m.label,
        }));
      series.setMarkers(sorted);
    } catch {
      // ignore in headless/mocked chart instances
    }
  }, [tradeMarkers, chartType, numericCandles]);

  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    for (const line of analysisPriceLinesRef.current) {
      try {
        series.removePriceLine(line);
      } catch {
        // ignore
      }
    }
    analysisPriceLinesRef.current = [];
    for (const ov of analysisOverlays) {
      if (!Number.isFinite(ov.price)) continue;
      try {
        const pl = series.createPriceLine({
          price: ov.price,
          color: ov.color,
          lineWidth: 1,
          lineStyle:
            ov.lineStyle === "dotted"
              ? LineStyle.Dotted
              : ov.lineStyle === "solid"
              ? LineStyle.Solid
              : LineStyle.Dashed,
          axisLabelVisible: true,
          title: ov.title,
        });
        analysisPriceLinesRef.current.push(pl);
      } catch {
        // ignore in headless/mocked chart instances
      }
    }
  }, [analysisOverlays, chartType, numericCandles]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;

    if (seriesRef.current) {
      chart.removeSeries(seriesRef.current);
      seriesRef.current = null;
    }

    const lineOptions = {
      priceLineVisible: preferences.showLastPriceLine,
      lastValueVisible: preferences.showLastPriceLine,
    };

    if (chartType === "line") {
      const lineSeries = chart.addLineSeries({
        color: "#D6A94F",
        lineWidth: 2,
        ...lineOptions,
      });
      lineSeries.setData(
        numericCandles.map((c) => ({
          time: c.time as UTCTimestamp,
          value: c.close,
        }))
      );
      seriesRef.current = lineSeries;
    } else if (chartType === "area") {
      const areaSeries = chart.addAreaSeries({
        lineColor: "#D6A94F",
        topColor: "rgba(214, 169, 79, 0.30)",
        bottomColor: "rgba(214, 169, 79, 0.02)",
        lineWidth: 2,
        ...lineOptions,
      });
      areaSeries.setData(
        numericCandles.map((c) => ({
          time: c.time as UTCTimestamp,
          value: c.close,
        }))
      );
      seriesRef.current = areaSeries;
    } else if (chartType === "bar") {
      const barSeries = chart.addBarSeries({
        upColor: preferences.upColor || "#20C997",
        downColor: preferences.downColor || "#F05D5E",
        ...lineOptions,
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
      const upColor = preferences.upColor || "#20C997";
      const downColor = preferences.downColor || "#F05D5E";
      const candleSeries = chart.addCandlestickSeries({
        upColor,
        downColor,
        borderUpColor: upColor,
        borderDownColor: downColor,
        wickUpColor: upColor,
        wickDownColor: downColor,
        ...lineOptions,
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

    lastCandleTimeRef.current =
      numericCandles.length > 0
        ? numericCandles[numericCandles.length - 1].time
        : 0;
    chart.timeScale().fitContent();
  }, [chartType, numericCandles, preferences]);

  // Smooth incremental live candle updates from WebSocket without resetting scroll/zoom
  useEffect(() => {
    const series = seriesRef.current;
    if (!series || !liveCandle) return;
    if (liveCandle.time < lastCandleTimeRef.current) return;

    try {
      if (chartType === "line" || chartType === "area") {
        (series as ISeriesApi<"Line" | "Area">).update({
          time: liveCandle.time as UTCTimestamp,
          value: liveCandle.close,
        });
      } else {
        (series as ISeriesApi<"Candlestick" | "Bar">).update({
          time: liveCandle.time as UTCTimestamp,
          open: liveCandle.open,
          high: liveCandle.high,
          low: liveCandle.low,
          close: liveCandle.close,
        });
      }
      lastCandleTimeRef.current = liveCandle.time;
    } catch {
      // Ignore transient series synchronization errors during chart type transitions
    }
  }, [liveCandle, chartType]);

  // Render overlay indicator series
  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    try {
      const sorted = [...tradeMarkers]
        .filter((m) => Number.isFinite(m.time))
        .sort((a, b) => a.time - b.time)
        .map((m) => ({
          time: m.time as UTCTimestamp,
          position: (m.direction === "CALL" ? "belowBar" : "aboveBar") as "belowBar" | "aboveBar",
          color: m.direction === "CALL" ? "#20C997" : "#F05D5E",
          shape: (m.direction === "CALL" ? "arrowUp" : "arrowDown") as "arrowUp" | "arrowDown",
          text: m.label,
        }));
      series.setMarkers(sorted);
    } catch {
      // ignore in headless/mocked chart instances
    }
  }, [tradeMarkers, chartType, numericCandles]);

  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    for (const line of analysisPriceLinesRef.current) {
      try {
        series.removePriceLine(line);
      } catch {
        // ignore
      }
    }
    analysisPriceLinesRef.current = [];
    for (const ov of analysisOverlays) {
      if (!Number.isFinite(ov.price)) continue;
      try {
        const pl = series.createPriceLine({
          price: ov.price,
          color: ov.color,
          lineWidth: 1,
          lineStyle:
            ov.lineStyle === "dotted"
              ? LineStyle.Dotted
              : ov.lineStyle === "solid"
              ? LineStyle.Solid
              : LineStyle.Dashed,
          axisLabelVisible: true,
          title: ov.title,
        });
        analysisPriceLinesRef.current.push(pl);
      } catch {
        // ignore in headless/mocked chart instances
      }
    }
  }, [analysisOverlays, chartType, numericCandles]);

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
    const series = seriesRef.current;
    if (!series) return;
    try {
      const sorted = [...tradeMarkers]
        .filter((m) => Number.isFinite(m.time))
        .sort((a, b) => a.time - b.time)
        .map((m) => ({
          time: m.time as UTCTimestamp,
          position: (m.direction === "CALL" ? "belowBar" : "aboveBar") as "belowBar" | "aboveBar",
          color: m.direction === "CALL" ? "#20C997" : "#F05D5E",
          shape: (m.direction === "CALL" ? "arrowUp" : "arrowDown") as "arrowUp" | "arrowDown",
          text: m.label,
        }));
      series.setMarkers(sorted);
    } catch {
      // ignore in headless/mocked chart instances
    }
  }, [tradeMarkers, chartType, numericCandles]);

  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    for (const line of analysisPriceLinesRef.current) {
      try {
        series.removePriceLine(line);
      } catch {
        // ignore
      }
    }
    analysisPriceLinesRef.current = [];
    for (const ov of analysisOverlays) {
      if (!Number.isFinite(ov.price)) continue;
      try {
        const pl = series.createPriceLine({
          price: ov.price,
          color: ov.color,
          lineWidth: 1,
          lineStyle:
            ov.lineStyle === "dotted"
              ? LineStyle.Dotted
              : ov.lineStyle === "solid"
              ? LineStyle.Solid
              : LineStyle.Dashed,
          axisLabelVisible: true,
          title: ov.title,
        });
        analysisPriceLinesRef.current.push(pl);
      } catch {
        // ignore in headless/mocked chart instances
      }
    }
  }, [analysisOverlays, chartType, numericCandles]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart) return;
    const barSpacing = Math.max(3, Math.round((zoomLevel / 100) * 8));
    chart.timeScale().applyOptions({ barSpacing });
  }, [zoomLevel]);

  useEffect(() => {
    const series = seriesRef.current;
    if (!series) return;
    for (const line of analysisPriceLinesRef.current) {
      try {
        series.removePriceLine(line);
      } catch {
        // ignore
      }
    }
    analysisPriceLinesRef.current = [];
    for (const ov of analysisOverlays) {
      if (!Number.isFinite(ov.price)) continue;
      try {
        const pl = series.createPriceLine({
          price: ov.price,
          color: ov.color,
          lineWidth: 1,
          lineStyle:
            ov.lineStyle === "dotted"
              ? LineStyle.Dotted
              : ov.lineStyle === "solid"
              ? LineStyle.Solid
              : LineStyle.Dashed,
          axisLabelVisible: true,
          title: ov.title,
        });
        analysisPriceLinesRef.current.push(pl);
      } catch {
        // ignore in headless/mocked chart instances
      }
    }
  }, [analysisOverlays, chartType, numericCandles]);

  useEffect(() => {
    const chart = chartRef.current;
    if (!chart || resetNonce === 0) return;
    chart.timeScale().fitContent();
  }, [resetNonce]);

  return (
    <div
      ref={containerRef}
      data-testid="lightweight-chart-canvas"
      className="h-full min-h-[320px] w-full"
    />
  );
});
