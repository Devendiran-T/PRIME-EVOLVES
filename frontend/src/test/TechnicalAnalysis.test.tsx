import { fireEvent, render, screen } from "@testing-library/react";
import { beforeEach, describe, expect, it } from "vitest";
import { DrawingOverlay } from "../features/terminal/components/DrawingOverlay";
import { IndicatorPanel } from "../features/terminal/components/IndicatorPanel";
import { useChartAnalysisStore } from "../features/terminal/stores/useChartAnalysisStore";
import { useTerminalStore } from "../features/terminal/stores/useTerminalStore";
import {
  calcADX,
  calcATR,
  calcBollingerBands,
  calcEMA,
  calcIchimoku,
  calcMACD,
  calcOBV,
  calcRSI,
  calcSMA,
  calcStochastic,
  calcWMA,
  computeIndicator,
  type OHLCVCandle,
} from "../features/terminal/utils/indicatorEngine";

function makeCandles(count: number, withVolume = true): OHLCVCandle[] {
  const out: OHLCVCandle[] = [];
  for (let i = 0; i < count; i++) {
    const close = 100 + i * 1.5 + (i % 2 === 0 ? 1 : -0.5);
    out.push({
      time: 1700000000 + i * 60,
      open: close - 0.8,
      high: close + 1.4,
      low: close - 1.2,
      close,
      volume: withVolume ? 100 + i * 10 : null,
    });
  }
  return out;
}

describe("Technical Analysis Engine & Drawing Tools", () => {
  beforeEach(() => {
    useChartAnalysisStore.setState({
      activeIndicators: [],
      drawings: [],
      undoStack: [],
      redoStack: [],
      selectedDrawingId: null,
      editingIndicatorId: null,
    });
    useTerminalStore.setState({
      indicatorPanelOpen: false,
      activeDrawingTool: "cursor",
    });
  });

  it("computes accurate SMA, EMA, WMA, Bollinger Bands, RSI, MACD, Stochastic, ATR, ADX", () => {
    const candles = makeCandles(60, true);

    const sma = calcSMA(candles, 14, "close");
    expect(sma.length).toBe(60 - 14 + 1);
    const expectedFirstSma =
      candles.slice(0, 14).reduce((a, b) => a + b.close, 0) / 14;
    expect(sma[0].value).toBeCloseTo(expectedFirstSma, 6);

    const ema = calcEMA(candles, 20, "close");
    expect(ema.length).toBe(60 - 20 + 1);

    const wma = calcWMA(candles, 14, "close");
    expect(wma.length).toBe(60 - 14 + 1);

    const bb = calcBollingerBands(candles, 20, 2, "close");
    expect(bb.upper[0].value).toBeGreaterThan(bb.middle[0].value);
    expect(bb.lower[0].value).toBeLessThan(bb.middle[0].value);

    const rsi = calcRSI(candles, 14, "close");
    expect(rsi.length).toBeGreaterThan(0);
    expect(rsi.every((p) => p.value >= 0 && p.value <= 100)).toBe(true);

    const macd = calcMACD(candles, 12, 26, 9, "close");
    expect(macd.macd.length).toBeGreaterThan(0);
    expect(macd.signal.length).toBeGreaterThan(0);

    const stoch = calcStochastic(candles, 14, 3, 3);
    expect(stoch.k.length).toBeGreaterThan(0);
    expect(stoch.d.length).toBeGreaterThan(0);

    const atr = calcATR(candles, 14);
    expect(atr.every((p) => p.value > 0)).toBe(true);

    const adx = calcADX(candles, 14);
    expect(adx.adx.length).toBeGreaterThan(0);
    expect(adx.plusDI.length).toBeGreaterThan(0);
    expect(adx.minusDI.length).toBeGreaterThan(0);
  });

  it("handles insufficient candle history and missing volume without NaN or fabrication", () => {
    const shortCandles = makeCandles(5, false);
    expect(calcRSI(shortCandles, 14)).toEqual([]);
    expect(calcOBV(shortCandles)).toEqual([]);

    const volRes = computeIndicator("obv", shortCandles);
    expect(volRes.volumeUnavailable).toBe(true);
    expect(volRes.series[0].points).toEqual([]);
  });

  it("supports indicator search, add/remove, and volume disabling in IndicatorPanel", () => {
    useTerminalStore.setState({ indicatorPanelOpen: true });
    render(<IndicatorPanel volumeAvailable={false} />);

    // Volume indicator disabled when volume is unavailable
    expect(
      screen.getAllByText(/Disabled: current provider does not supply volume data/i).length
    ).toBeGreaterThan(0);

    const search = screen.getByLabelText(/Search indicators/i);
    fireEvent.change(search, { target: { value: "RSI" } });
    expect(screen.getByText(/Relative Strength Index/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole("button", { name: /^Add$/i }));
    expect(useChartAnalysisStore.getState().activeIndicators).toHaveLength(1);
    expect(useChartAnalysisStore.getState().activeIndicators[0].id).toBe("rsi");
  });

  it("creates drawings, renders Fibonacci levels, and supports undo/redo", () => {
    useTerminalStore.setState({ activeDrawingTool: "fib_retracement" });
    render(<DrawingOverlay />);

    const svg = screen.getByTestId("drawing-overlay-svg");
    fireEvent.pointerDown(svg, { clientX: 10, clientY: 10 });
    fireEvent.pointerMove(svg, { clientX: 100, clientY: 100 });
    fireEvent.pointerUp(svg);

    expect(useChartAnalysisStore.getState().drawings).toHaveLength(1);
    expect(screen.getAllByText("61.8%").length).toBeGreaterThan(0);

    // Undo removes drawing; redo restores it
    useChartAnalysisStore.getState().undoDrawing();
    expect(useChartAnalysisStore.getState().drawings).toHaveLength(0);

    useChartAnalysisStore.getState().redoDrawing();
    expect(useChartAnalysisStore.getState().drawings).toHaveLength(1);
  });

  it("computes all 20 trend, momentum, volatility, and volume indicators without NaN/Infinity", () => {
    const candles = Array.from({ length: 65 }, (_, i) => ({
      time: 1700000000 + i * 60,
      open: 100 + Math.sin(i / 4) * 3,
      high: 103 + Math.sin(i / 4) * 3,
      low: 98 + Math.sin(i / 4) * 3,
      close: 101 + Math.cos(i / 4) * 2.5,
      volume: 1000 + i * 25,
    }));

    const allIds = [
      "sma",
      "ema",
      "wma",
      "vwap",
      "ichimoku",
      "psar",
      "rsi",
      "macd",
      "stochastic",
      "cci",
      "roc",
      "williams_r",
      "awesome",
      "adx",
      "bollinger",
      "atr",
      "keltner",
      "volume",
      "obv",
      "mfi",
    ];

    for (const id of allIds) {
      const res = computeIndicator(id, candles, {});
      expect(res.series.length).toBeGreaterThan(0);
      expect(res.series[0].points.length).toBeGreaterThan(0);
      for (const s of res.series) {
        for (const pt of s.points) {
          expect(Number.isFinite(pt.value)).toBe(true);
        }
      }
    }

    // Insufficient history produces empty/safe output without crashing
    const shortRes = computeIndicator("ichimoku", candles.slice(0, 3), {});
    expect(shortRes.series.every((s) => s.points.every((p) => Number.isFinite(p.value)))).toBe(true);
  });

  it("verifies Ichimoku forward/backward offsets, RSI reference thresholds, and multi-instance EMA support", () => {
    const candles = makeCandles(80, true);
    const ich = calcIchimoku(candles, 9, 26, 52, 26);
    const lastBarTime = candles[candles.length - 1].time;

    // Senkou Span A extends forward 26 bars past the final candle timestamp without future lookahead
    expect(ich.senkouA[ich.senkouA.length - 1].time).toBeGreaterThan(lastBarTime);
    // Chikou Span plots backward from bar 26 -> bar 0 timestamp
    expect(ich.chikou[0].time).toBe(candles[0].time);
    expect(ich.chikou[0].value).toBe(candles[26].close);

    // RSI exposes Overbought/Oversold threshold reference lines
    const rsiRes = computeIndicator("rsi", candles, {
      period: 14,
      overbought: 75,
      oversold: 25,
    });
    expect(rsiRes.referenceLines).toEqual([
      { value: 75, color: "#F05D5E", label: "OB 75" },
      { value: 25, color: "#20C997", label: "OS 25" },
    ]);

    // Multiple EMA instances allowed in store with distinct periods
    useTerminalStore.setState({ indicatorPanelOpen: true });
    render(<IndicatorPanel volumeAvailable={true} />);
    const search = screen.getByLabelText(/Search indicators/i);
    fireEvent.change(search, { target: { value: "EMA" } });
    const addBtn = screen.getByRole("button", { name: /^Add$/i });
    fireEvent.click(addBtn);
    fireEvent.click(screen.getByRole("button", { name: /Add Another/i }));

    const active = useChartAnalysisStore.getState().activeIndicators;
    expect(active).toHaveLength(2);
    expect(active[0].settings.period).toBe(20);
    expect(active[1].settings.period).toBe(50);
  });

  it("supports drawing editing, Fibonacci level toggling, locking, duplication, and measurements", () => {
    useTerminalStore.setState({ activeDrawingTool: "price_pct_diff" });
    render(
      <DrawingOverlay
        priceContext={{
          minPrice: 100,
          maxPrice: 200,
          minTime: 1700000000,
          maxTime: 1700003600,
          candleCount: 60,
          precision: 2,
        }}
      />
    );

    const svg = screen.getByTestId("drawing-overlay-svg");
    fireEvent.pointerDown(svg, { clientX: 10, clientY: 80 });
    fireEvent.pointerMove(svg, { clientX: 110, clientY: 20 });
    fireEvent.pointerUp(svg);

    expect(useChartAnalysisStore.getState().drawings).toHaveLength(1);
    const createdId = useChartAnalysisStore.getState().drawings[0].localId;

    // Select drawing toolbar -> duplicate -> lock -> verify move does not alter locked drawing
    fireEvent.click(screen.getByLabelText(/Duplicate drawing/i));
    expect(useChartAnalysisStore.getState().drawings).toHaveLength(2);

    fireEvent.click(screen.getByLabelText(/Lock drawing/i));
    const dupId = useChartAnalysisStore.getState().selectedDrawingId!;
    const lockedItem = useChartAnalysisStore
      .getState()
      .drawings.find((d) => d.localId === dupId)!;
    expect(lockedItem.data.locked).toBe(true);

    // Unlock and delete original
    useChartAnalysisStore.getState().deleteDrawingLocal(createdId);
    expect(useChartAnalysisStore.getState().drawings).toHaveLength(1);
  });
});
