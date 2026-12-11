export interface OHLCVCandle {
  time: number; // Unix seconds UTC
  open: number;
  high: number;
  low: number;
  close: number;
  volume?: number | null;
}

export type PriceSource = "open" | "high" | "low" | "close" | "hl2";

export interface IndicatorPoint {
  time: number;
  value: number;
}

export interface IndicatorOutputSeries {
  key: string;
  label: string;
  color: string;
  lineWidth?: number;
  lineStyle?: "solid" | "dashed" | "dotted";
  seriesType?: "line" | "histogram" | "dots";
  points: IndicatorPoint[];
}

export interface IndicatorReferenceLine {
  value: number;
  color: string;
  label?: string;
}

export interface IndicatorCalculationResult {
  indicatorId: string;
  placement: "overlay" | "pane";
  insufficientData: boolean;
  volumeUnavailable: boolean;
  series: IndicatorOutputSeries[];
  referenceLines?: IndicatorReferenceLine[];
}

export interface IndicatorSettings {
  period?: number;
  fastPeriod?: number;
  slowPeriod?: number;
  signalPeriod?: number;
  kPeriod?: number;
  dPeriod?: number;
  smooth?: number;
  stdDev?: number;
  atrPeriod?: number;
  multiplier?: number;
  tenkanPeriod?: number;
  kijunPeriod?: number;
  senkouBPeriod?: number;
  displacement?: number;
  showTenkan?: boolean;
  showKijun?: boolean;
  showSenkouA?: boolean;
  showSenkouB?: boolean;
  showChikou?: boolean;
  bullishColor?: string;
  bearishColor?: string;
  sessionReset?: boolean;
  step?: number;
  maxStep?: number;
  overbought?: number;
  oversold?: number;
  source?: PriceSource;
  color?: string;
  upperColor?: string;
  lowerColor?: string;
  lineWidth?: number;
  lineStyle?: "solid" | "dashed" | "dotted";
}

export function hasValidVolume(candles: OHLCVCandle[]): boolean {
  return candles.some(
    (c) => c.volume !== null && c.volume !== undefined && Number.isFinite(c.volume) && c.volume > 0
  );
}

export function extractSource(c: OHLCVCandle, source: PriceSource = "close"): number {
  switch (source) {
    case "open":
      return c.open;
    case "high":
      return c.high;
    case "low":
      return c.low;
    case "hl2":
      return (c.high + c.low) / 2;
    default:
      return c.close;
  }
}

function finitePoints(points: IndicatorPoint[]): IndicatorPoint[] {
  return points.filter((p) => Number.isFinite(p.value) && Number.isFinite(p.time));
}

export function calcSMA(
  candles: OHLCVCandle[],
  period = 14,
  source: PriceSource = "close"
): IndicatorPoint[] {
  if (period < 1 || candles.length < period) return [];
  const out: IndicatorPoint[] = [];
  let sum = 0;
  for (let i = 0; i < candles.length; i++) {
    sum += extractSource(candles[i], source);
    if (i >= period) {
      sum -= extractSource(candles[i - period], source);
    }
    if (i >= period - 1) {
      out.push({ time: candles[i].time, value: sum / period });
    }
  }
  return finitePoints(out);
}

export function calcEMAValues(values: number[], period: number): (number | null)[] {
  const out: (number | null)[] = new Array(values.length).fill(null);
  if (period < 1 || values.length < period) return out;
  let sum = 0;
  for (let i = 0; i < period; i++) sum += values[i];
  let ema = sum / period;
  out[period - 1] = ema;
  const k = 2 / (period + 1);
  for (let i = period; i < values.length; i++) {
    ema = values[i] * k + ema * (1 - k);
    out[i] = ema;
  }
  return out;
}

export function calcEMA(
  candles: OHLCVCandle[],
  period = 20,
  source: PriceSource = "close"
): IndicatorPoint[] {
  const vals = candles.map((c) => extractSource(c, source));
  const emas = calcEMAValues(vals, period);
  const out: IndicatorPoint[] = [];
  for (let i = 0; i < candles.length; i++) {
    const v = emas[i];
    if (v !== null) out.push({ time: candles[i].time, value: v });
  }
  return finitePoints(out);
}

export function calcWMA(
  candles: OHLCVCandle[],
  period = 14,
  source: PriceSource = "close"
): IndicatorPoint[] {
  if (period < 1 || candles.length < period) return [];
  const denom = (period * (period + 1)) / 2;
  const out: IndicatorPoint[] = [];
  for (let i = period - 1; i < candles.length; i++) {
    let weightedSum = 0;
    for (let j = 0; j < period; j++) {
      weightedSum += extractSource(candles[i - period + 1 + j], source) * (j + 1);
    }
    out.push({ time: candles[i].time, value: weightedSum / denom });
  }
  return finitePoints(out);
}

export function calcVWAP(
  candles: OHLCVCandle[],
  sessionReset = true
): IndicatorPoint[] {
  if (!hasValidVolume(candles)) return [];
  let cumPV = 0;
  let cumVol = 0;
  let activeDay = "";
  const out: IndicatorPoint[] = [];
  for (const c of candles) {
    if (sessionReset) {
      const dayKey = new Date(c.time * 1000).toISOString().slice(0, 10);
      if (dayKey !== activeDay) {
        activeDay = dayKey;
        cumPV = 0;
        cumVol = 0;
      }
    }
    const vol = c.volume ?? 0;
    if (vol <= 0) continue;
    const tp = (c.high + c.low + c.close) / 3;
    cumPV += tp * vol;
    cumVol += vol;
    if (cumVol > 0) {
      out.push({ time: c.time, value: cumPV / cumVol });
    }
  }
  return finitePoints(out);
}

export function calcBollingerBands(
  candles: OHLCVCandle[],
  period = 20,
  stdDev = 2,
  source: PriceSource = "close"
): { upper: IndicatorPoint[]; middle: IndicatorPoint[]; lower: IndicatorPoint[] } {
  if (period < 1 || candles.length < period) {
    return { upper: [], middle: [], lower: [] };
  }
  const upper: IndicatorPoint[] = [];
  const middle: IndicatorPoint[] = [];
  const lower: IndicatorPoint[] = [];
  for (let i = period - 1; i < candles.length; i++) {
    const slice = candles.slice(i - period + 1, i + 1).map((c) => extractSource(c, source));
    const mean = slice.reduce((a, b) => a + b, 0) / period;
    const variance = slice.reduce((a, b) => a + (b - mean) ** 2, 0) / period;
    const sd = Math.sqrt(variance);
    const t = candles[i].time;
    middle.push({ time: t, value: mean });
    upper.push({ time: t, value: mean + stdDev * sd });
    lower.push({ time: t, value: mean - stdDev * sd });
  }
  return {
    upper: finitePoints(upper),
    middle: finitePoints(middle),
    lower: finitePoints(lower),
  };
}

export function calcRSI(
  candles: OHLCVCandle[],
  period = 14,
  source: PriceSource = "close"
): IndicatorPoint[] {
  if (period < 1 || candles.length <= period) return [];
  const vals = candles.map((c) => extractSource(c, source));
  let gainSum = 0;
  let lossSum = 0;
  for (let i = 1; i <= period; i++) {
    const diff = vals[i] - vals[i - 1];
    if (diff >= 0) gainSum += diff;
    else lossSum += Math.abs(diff);
  }
  let avgGain = gainSum / period;
  let avgLoss = lossSum / period;
  const out: IndicatorPoint[] = [];

  const pushRsi = (idx: number) => {
    const rs = avgLoss === 0 ? Infinity : avgGain / avgLoss;
    const rsi = avgLoss === 0 ? 100 : 100 - 100 / (1 + rs);
    out.push({ time: candles[idx].time, value: rsi });
  };
  pushRsi(period);

  for (let i = period + 1; i < vals.length; i++) {
    const diff = vals[i] - vals[i - 1];
    const gain = diff > 0 ? diff : 0;
    const loss = diff < 0 ? Math.abs(diff) : 0;
    avgGain = (avgGain * (period - 1) + gain) / period;
    avgLoss = (avgLoss * (period - 1) + loss) / period;
    pushRsi(i);
  }
  return finitePoints(out);
}

export function calcMACD(
  candles: OHLCVCandle[],
  fastPeriod = 12,
  slowPeriod = 26,
  signalPeriod = 9,
  source: PriceSource = "close"
): { macd: IndicatorPoint[]; signal: IndicatorPoint[]; histogram: IndicatorPoint[] } {
  const vals = candles.map((c) => extractSource(c, source));
  const fast = calcEMAValues(vals, fastPeriod);
  const slow = calcEMAValues(vals, slowPeriod);

  const macdRaw: number[] = [];
  const macdIndices: number[] = [];
  for (let i = 0; i < candles.length; i++) {
    if (fast[i] !== null && slow[i] !== null) {
      macdRaw.push((fast[i] as number) - (slow[i] as number));
      macdIndices.push(i);
    }
  }
  const signalVals = calcEMAValues(macdRaw, signalPeriod);
  const macd: IndicatorPoint[] = [];
  const signal: IndicatorPoint[] = [];
  const histogram: IndicatorPoint[] = [];

  for (let j = 0; j < macdRaw.length; j++) {
    const t = candles[macdIndices[j]].time;
    macd.push({ time: t, value: macdRaw[j] });
    const sig = signalVals[j];
    if (sig !== null) {
      signal.push({ time: t, value: sig });
      histogram.push({ time: t, value: macdRaw[j] - sig });
    }
  }
  return {
    macd: finitePoints(macd),
    signal: finitePoints(signal),
    histogram: finitePoints(histogram),
  };
}

export function calcStochastic(
  candles: OHLCVCandle[],
  kPeriod = 14,
  dPeriod = 3,
  smooth = 3
): { k: IndicatorPoint[]; d: IndicatorPoint[] } {
  if (candles.length < kPeriod) return { k: [], d: [] };
  const rawK: { time: number; value: number }[] = [];
  for (let i = kPeriod - 1; i < candles.length; i++) {
    const win = candles.slice(i - kPeriod + 1, i + 1);
    const highest = Math.max(...win.map((c) => c.high));
    const lowest = Math.min(...win.map((c) => c.low));
    const range = highest - lowest;
    const val = range === 0 ? 50 : ((candles[i].close - lowest) / range) * 100;
    rawK.push({ time: candles[i].time, value: val });
  }
  const smoothK: IndicatorPoint[] = [];
  for (let i = smooth - 1; i < rawK.length; i++) {
    const avg =
      rawK.slice(i - smooth + 1, i + 1).reduce((a, b) => a + b.value, 0) / smooth;
    smoothK.push({ time: rawK[i].time, value: avg });
  }
  const d: IndicatorPoint[] = [];
  for (let i = dPeriod - 1; i < smoothK.length; i++) {
    const avg =
      smoothK.slice(i - dPeriod + 1, i + 1).reduce((a, b) => a + b.value, 0) / dPeriod;
    d.push({ time: smoothK[i].time, value: avg });
  }
  return { k: finitePoints(smoothK), d: finitePoints(d) };
}

export function calcATR(candles: OHLCVCandle[], period = 14): IndicatorPoint[] {
  if (candles.length <= period) return [];
  const trs: number[] = [];
  for (let i = 1; i < candles.length; i++) {
    const c = candles[i];
    const prevClose = candles[i - 1].close;
    trs.push(
      Math.max(c.high - c.low, Math.abs(c.high - prevClose), Math.abs(c.low - prevClose))
    );
  }
  let atr = trs.slice(0, period).reduce((a, b) => a + b, 0) / period;
  const out: IndicatorPoint[] = [{ time: candles[period].time, value: atr }];
  for (let i = period; i < trs.length; i++) {
    atr = (atr * (period - 1) + trs[i]) / period;
    out.push({ time: candles[i + 1].time, value: atr });
  }
  return finitePoints(out);
}

export function calcADX(
  candles: OHLCVCandle[],
  period = 14
): { adx: IndicatorPoint[]; plusDI: IndicatorPoint[]; minusDI: IndicatorPoint[] } {
  if (candles.length < period * 2) return { adx: [], plusDI: [], minusDI: [] };
  const tr: number[] = [];
  const pdm: number[] = [];
  const mdm: number[] = [];
  for (let i = 1; i < candles.length; i++) {
    const cur = candles[i];
    const prev = candles[i - 1];
    tr.push(
      Math.max(cur.high - cur.low, Math.abs(cur.high - prev.close), Math.abs(cur.low - prev.close))
    );
    const up = cur.high - prev.high;
    const down = prev.low - cur.low;
    pdm.push(up > down && up > 0 ? up : 0);
    mdm.push(down > up && down > 0 ? down : 0);
  }

  let sTR = tr.slice(0, period).reduce((a, b) => a + b, 0);
  let sPDM = pdm.slice(0, period).reduce((a, b) => a + b, 0);
  let sMDM = mdm.slice(0, period).reduce((a, b) => a + b, 0);

  const plusDI: IndicatorPoint[] = [];
  const minusDI: IndicatorPoint[] = [];
  const dxList: { time: number; dx: number }[] = [];

  for (let i = period; i < tr.length; i++) {
    if (i > period) {
      sTR = sTR - sTR / period + tr[i];
      sPDM = sPDM - sPDM / period + pdm[i];
      sMDM = sMDM - sMDM / period + mdm[i];
    }
    const pdi = sTR === 0 ? 0 : (sPDM / sTR) * 100;
    const mdi = sTR === 0 ? 0 : (sMDM / sTR) * 100;
    const t = candles[i + 1].time;
    plusDI.push({ time: t, value: pdi });
    minusDI.push({ time: t, value: mdi });
    const dx = pdi + mdi === 0 ? 0 : (Math.abs(pdi - mdi) / (pdi + mdi)) * 100;
    dxList.push({ time: t, dx });
  }

  const adx: IndicatorPoint[] = [];
  if (dxList.length >= period) {
    let curAdx = dxList.slice(0, period).reduce((a, b) => a + b.dx, 0) / period;
    adx.push({ time: dxList[period - 1].time, value: curAdx });
    for (let i = period; i < dxList.length; i++) {
      curAdx = (curAdx * (period - 1) + dxList[i].dx) / period;
      adx.push({ time: dxList[i].time, value: curAdx });
    }
  }

  return {
    adx: finitePoints(adx),
    plusDI: finitePoints(plusDI),
    minusDI: finitePoints(minusDI),
  };
}

export function calcCCI(candles: OHLCVCandle[], period = 20): IndicatorPoint[] {
  if (candles.length < period) return [];
  const tps = candles.map((c) => (c.high + c.low + c.close) / 3);
  const out: IndicatorPoint[] = [];
  for (let i = period - 1; i < candles.length; i++) {
    const slice = tps.slice(i - period + 1, i + 1);
    const mean = slice.reduce((a, b) => a + b, 0) / period;
    const md = slice.reduce((a, b) => a + Math.abs(b - mean), 0) / period;
    out.push({
      time: candles[i].time,
      value: md === 0 ? 0 : (tps[i] - mean) / (0.015 * md),
    });
  }
  return finitePoints(out);
}

export function calcROC(
  candles: OHLCVCandle[],
  period = 12,
  source: PriceSource = "close"
): IndicatorPoint[] {
  if (candles.length <= period) return [];
  const out: IndicatorPoint[] = [];
  for (let i = period; i < candles.length; i++) {
    const prev = extractSource(candles[i - period], source);
    const cur = extractSource(candles[i], source);
    if (prev !== 0) {
      out.push({ time: candles[i].time, value: ((cur - prev) / prev) * 100 });
    }
  }
  return finitePoints(out);
}

export function calcWilliamsR(candles: OHLCVCandle[], period = 14): IndicatorPoint[] {
  if (candles.length < period) return [];
  const out: IndicatorPoint[] = [];
  for (let i = period - 1; i < candles.length; i++) {
    const win = candles.slice(i - period + 1, i + 1);
    const highest = Math.max(...win.map((c) => c.high));
    const lowest = Math.min(...win.map((c) => c.low));
    const denom = highest - lowest;
    out.push({
      time: candles[i].time,
      value: denom === 0 ? -50 : ((highest - candles[i].close) / denom) * -100,
    });
  }
  return finitePoints(out);
}

export function calcAwesomeOscillator(
  candles: OHLCVCandle[],
  fast = 5,
  slow = 34
): IndicatorPoint[] {
  if (candles.length < slow) return [];
  const smaFast = calcSMA(candles, fast, "hl2");
  const smaSlow = calcSMA(candles, slow, "hl2");
  const fastMap = new Map(smaFast.map((p) => [p.time, p.value]));
  return finitePoints(
    smaSlow
      .filter((p) => fastMap.has(p.time))
      .map((p) => ({ time: p.time, value: (fastMap.get(p.time) as number) - p.value }))
  );
}

export function calcOBV(candles: OHLCVCandle[]): IndicatorPoint[] {
  if (!hasValidVolume(candles) || candles.length === 0) return [];
  let obv = 0;
  const out: IndicatorPoint[] = [{ time: candles[0].time, value: 0 }];
  for (let i = 1; i < candles.length; i++) {
    const vol = candles[i].volume ?? 0;
    if (candles[i].close > candles[i - 1].close) obv += vol;
    else if (candles[i].close < candles[i - 1].close) obv -= vol;
    out.push({ time: candles[i].time, value: obv });
  }
  return finitePoints(out);
}

export function calcMFI(candles: OHLCVCandle[], period = 14): IndicatorPoint[] {
  if (!hasValidVolume(candles) || candles.length <= period) return [];
  const tps = candles.map((c) => (c.high + c.low + c.close) / 3);
  const pos: number[] = [0];
  const neg: number[] = [0];
  for (let i = 1; i < candles.length; i++) {
    const mf = tps[i] * (candles[i].volume ?? 0);
    pos.push(tps[i] > tps[i - 1] ? mf : 0);
    neg.push(tps[i] < tps[i - 1] ? mf : 0);
  }
  const out: IndicatorPoint[] = [];
  for (let i = period; i < candles.length; i++) {
    const posSum = pos.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
    const negSum = neg.slice(i - period + 1, i + 1).reduce((a, b) => a + b, 0);
    const mfi = negSum === 0 ? 100 : 100 - 100 / (1 + posSum / negSum);
    out.push({ time: candles[i].time, value: mfi });
  }
  return finitePoints(out);
}

export function calcParabolicSAR(
  candles: OHLCVCandle[],
  step = 0.02,
  maxStep = 0.2
): IndicatorPoint[] {
  if (candles.length < 2) return [];
  let isUp = candles[1].close >= candles[0].close;
  let sar = isUp ? candles[0].low : candles[0].high;
  let ep = isUp ? candles[0].high : candles[0].low;
  let af = step;
  const out: IndicatorPoint[] = [];

  for (let i = 1; i < candles.length; i++) {
    const c = candles[i];
    sar = sar + af * (ep - sar);
    if (isUp) {
      if (c.low < sar) {
        isUp = false;
        sar = ep;
        ep = c.low;
        af = step;
      } else if (c.high > ep) {
        ep = c.high;
        af = Math.min(maxStep, af + step);
      }
    } else {
      if (c.high > sar) {
        isUp = true;
        sar = ep;
        ep = c.high;
        af = step;
      } else if (c.low < ep) {
        ep = c.low;
        af = Math.min(maxStep, af + step);
      }
    }
    out.push({ time: c.time, value: sar });
  }
  return finitePoints(out);
}

export function calcIchimoku(
  candles: OHLCVCandle[],
  tenkanP = 9,
  kijunP = 26,
  senkouBP = 52,
  displacement = 26
): {
  tenkan: IndicatorPoint[];
  kijun: IndicatorPoint[];
  senkouA: IndicatorPoint[];
  senkouB: IndicatorPoint[];
  chikou: IndicatorPoint[];
} {
  const mid = (slice: OHLCVCandle[]) =>
    (Math.max(...slice.map((c) => c.high)) + Math.min(...slice.map((c) => c.low))) / 2;

  const intervalSec =
    candles.length >= 2 ? Math.max(1, candles[1].time - candles[0].time) : 60;
  const lastCandleTime = candles.length > 0 ? candles[candles.length - 1].time : 0;

  const resolveForwardTime = (idx: number, shift: number) => {
    const targetIdx = idx + shift;
    if (targetIdx < candles.length) {
      return candles[targetIdx].time;
    }
    const extraBars = targetIdx - (candles.length - 1);
    return lastCandleTime + extraBars * intervalSec;
  };

  const tenkan: IndicatorPoint[] = [];
  const kijun: IndicatorPoint[] = [];
  const senkouA: IndicatorPoint[] = [];
  const senkouB: IndicatorPoint[] = [];
  const chikou: IndicatorPoint[] = [];

  for (let i = 0; i < candles.length; i++) {
    const t = candles[i].time;
    const tVal = i >= tenkanP - 1 ? mid(candles.slice(i - tenkanP + 1, i + 1)) : null;
    const kVal = i >= kijunP - 1 ? mid(candles.slice(i - kijunP + 1, i + 1)) : null;
    const bVal = i >= senkouBP - 1 ? mid(candles.slice(i - senkouBP + 1, i + 1)) : null;
    if (tVal !== null) tenkan.push({ time: t, value: tVal });
    if (kVal !== null) kijun.push({ time: t, value: kVal });
    if (tVal !== null && kVal !== null) {
      senkouA.push({
        time: resolveForwardTime(i, displacement),
        value: (tVal + kVal) / 2,
      });
    }
    if (bVal !== null) {
      senkouB.push({
        time: resolveForwardTime(i, displacement),
        value: bVal,
      });
    }
    if (i >= displacement) {
      chikou.push({
        time: candles[i - displacement].time,
        value: candles[i].close,
      });
    }
  }
  return {
    tenkan: finitePoints(tenkan),
    kijun: finitePoints(kijun),
    senkouA: finitePoints(senkouA),
    senkouB: finitePoints(senkouB),
    chikou: finitePoints(chikou),
  };
}

export function calcKeltnerChannels(
  candles: OHLCVCandle[],
  period = 20,
  atrPeriod = 10,
  multiplier = 2
): { upper: IndicatorPoint[]; middle: IndicatorPoint[]; lower: IndicatorPoint[] } {
  const ema = calcEMA(candles, period, "close");
  const atr = calcATR(candles, atrPeriod);
  const atrMap = new Map(atr.map((p) => [p.time, p.value]));
  const upper: IndicatorPoint[] = [];
  const middle: IndicatorPoint[] = [];
  const lower: IndicatorPoint[] = [];
  for (const p of ema) {
    const a = atrMap.get(p.time);
    if (a !== undefined) {
      middle.push(p);
      upper.push({ time: p.time, value: p.value + multiplier * a });
      lower.push({ time: p.time, value: p.value - multiplier * a });
    }
  }
  return { upper, middle, lower };
}

export function computeIndicator(
  indicatorId: string,
  candles: OHLCVCandle[],
  settings: IndicatorSettings = {}
): IndicatorCalculationResult {
  const color = settings.color ?? "#c8ff29";
  const lineWidth = settings.lineWidth ?? 2;
  const lineStyle = settings.lineStyle ?? "solid";
  const source = settings.source ?? "close";

  switch (indicatorId) {
    case "sma": {
      const pts = calcSMA(candles, settings.period ?? 14, source);
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "sma", label: `SMA(${settings.period ?? 14})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "ema": {
      const pts = calcEMA(candles, settings.period ?? 20, source);
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "ema", label: `EMA(${settings.period ?? 20})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "wma": {
      const pts = calcWMA(candles, settings.period ?? 14, source);
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "wma", label: `WMA(${settings.period ?? 14})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "vwap": {
      const volOk = hasValidVolume(candles);
      const pts = volOk ? calcVWAP(candles, settings.sessionReset ?? true) : [];
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: volOk && pts.length === 0,
        volumeUnavailable: !volOk,
        series: [{ key: "vwap", label: "VWAP", color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "bollinger": {
      const bb = calcBollingerBands(candles, settings.period ?? 20, settings.stdDev ?? 2, source);
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: bb.middle.length === 0,
        volumeUnavailable: false,
        series: [
          { key: "bb_upper", label: "BB Upper", color: settings.upperColor ?? color, lineWidth, lineStyle, points: bb.upper },
          { key: "bb_mid", label: "BB Middle", color: "#94a3b8", lineWidth: 1, lineStyle: "dashed", points: bb.middle },
          { key: "bb_lower", label: "BB Lower", color: settings.lowerColor ?? color, lineWidth, lineStyle, points: bb.lower },
        ],
      };
    }
    case "keltner": {
      const kc = calcKeltnerChannels(candles, settings.period ?? 20, settings.atrPeriod ?? 10, settings.multiplier ?? 2);
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: kc.middle.length === 0,
        volumeUnavailable: false,
        series: [
          { key: "kc_upper", label: "KC Upper", color, lineWidth, lineStyle, points: kc.upper },
          { key: "kc_mid", label: "KC Mid", color: "#94a3b8", lineWidth: 1, lineStyle: "dashed", points: kc.middle },
          { key: "kc_lower", label: "KC Lower", color, lineWidth, lineStyle, points: kc.lower },
        ],
      };
    }
    case "ichimoku": {
      const ich = calcIchimoku(
        candles,
        settings.tenkanPeriod ?? 9,
        settings.kijunPeriod ?? 26,
        settings.senkouBPeriod ?? 52,
        settings.displacement ?? 26
      );
      const series: IndicatorOutputSeries[] = [];
      if (settings.showTenkan !== false) {
        series.push({ key: "tenkan", label: "Tenkan", color: "#22d3ee", lineWidth, lineStyle, points: ich.tenkan });
      }
      if (settings.showKijun !== false) {
        series.push({ key: "kijun", label: "Kijun", color: "#f43f5e", lineWidth, lineStyle, points: ich.kijun });
      }
      if (settings.showSenkouA !== false) {
        series.push({
          key: "senkou_a",
          label: "Span A",
          color: settings.bullishColor ?? "#20C997",
          lineWidth: 1,
          lineStyle: "dashed",
          points: ich.senkouA,
        });
      }
      if (settings.showSenkouB !== false) {
        series.push({
          key: "senkou_b",
          label: "Span B",
          color: settings.bearishColor ?? "#F05D5E",
          lineWidth: 1,
          lineStyle: "dashed",
          points: ich.senkouB,
        });
      }
      if (settings.showChikou !== false) {
        series.push({
          key: "chikou",
          label: "Chikou",
          color: "#a78bfa",
          lineWidth: 1,
          lineStyle: "dotted",
          points: ich.chikou,
        });
      }
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: ich.tenkan.length === 0,
        volumeUnavailable: false,
        series,
      };
    }
    case "psar": {
      const pts = calcParabolicSAR(candles, settings.step ?? 0.02, settings.maxStep ?? 0.2);
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "psar", label: "PSAR", color, lineWidth, lineStyle: "dotted", points: pts }],
      };
    }
    case "rsi": {
      const pts = calcRSI(candles, settings.period ?? 14, source);
      const ob = settings.overbought ?? 70;
      const os = settings.oversold ?? 30;
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "rsi", label: `RSI(${settings.period ?? 14})`, color, lineWidth, lineStyle, points: pts }],
        referenceLines: [
          { value: ob, color: "#F05D5E", label: `OB ${ob}` },
          { value: os, color: "#20C997", label: `OS ${os}` },
        ],
      };
    }
    case "macd": {
      const m = calcMACD(candles, settings.fastPeriod ?? 12, settings.slowPeriod ?? 26, settings.signalPeriod ?? 9, source);
      return {
        indicatorId,
        placement: "pane",
        insufficientData: m.macd.length === 0,
        volumeUnavailable: false,
        series: [
          { key: "macd_hist", label: "Hist", color: "#64748b", seriesType: "histogram", points: m.histogram },
          { key: "macd_line", label: "MACD", color, lineWidth, lineStyle, points: m.macd },
          { key: "macd_sig", label: "Signal", color: "#f59e0b", lineWidth: 1, lineStyle, points: m.signal },
        ],
      };
    }
    case "stochastic": {
      const st = calcStochastic(candles, settings.kPeriod ?? 14, settings.dPeriod ?? 3, settings.smooth ?? 3);
      const ob = settings.overbought ?? 80;
      const os = settings.oversold ?? 20;
      return {
        indicatorId,
        placement: "pane",
        insufficientData: st.k.length === 0,
        volumeUnavailable: false,
        series: [
          { key: "stoch_k", label: "%K", color, lineWidth, lineStyle, points: st.k },
          { key: "stoch_d", label: "%D", color: "#f59e0b", lineWidth: 1, lineStyle, points: st.d },
        ],
        referenceLines: [
          { value: ob, color: "#F05D5E", label: `OB ${ob}` },
          { value: os, color: "#20C997", label: `OS ${os}` },
        ],
      };
    }
    case "cci": {
      const pts = calcCCI(candles, settings.period ?? 20);
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "cci", label: `CCI(${settings.period ?? 20})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "roc": {
      const pts = calcROC(candles, settings.period ?? 12, source);
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "roc", label: `ROC(${settings.period ?? 12})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "williams_r": {
      const pts = calcWilliamsR(candles, settings.period ?? 14);
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "williams_r", label: `%R(${settings.period ?? 14})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "awesome": {
      const pts = calcAwesomeOscillator(candles, settings.fastPeriod ?? 5, settings.slowPeriod ?? 34);
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "ao", label: "AO", color, seriesType: "histogram", points: pts }],
      };
    }
    case "atr": {
      const pts = calcATR(candles, settings.period ?? 14);
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "atr", label: `ATR(${settings.period ?? 14})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "adx": {
      const a = calcADX(candles, settings.period ?? 14);
      return {
        indicatorId,
        placement: "pane",
        insufficientData: a.adx.length === 0,
        volumeUnavailable: false,
        series: [
          { key: "adx", label: "ADX", color, lineWidth, lineStyle, points: a.adx },
          { key: "plus_di", label: "+DI", color: "#10b981", lineWidth: 1, lineStyle, points: a.plusDI },
          { key: "minus_di", label: "-DI", color: "#ef4444", lineWidth: 1, lineStyle, points: a.minusDI },
        ],
      };
    }
    case "volume": {
      const volOk = hasValidVolume(candles);
      const pts = volOk
        ? candles.map((c) => ({ time: c.time, value: c.volume ?? 0 }))
        : [];
      return {
        indicatorId,
        placement: "pane",
        insufficientData: volOk && pts.length === 0,
        volumeUnavailable: !volOk,
        series: [{ key: "volume", label: "Volume", color, seriesType: "histogram", points: pts }],
      };
    }
    case "obv": {
      const volOk = hasValidVolume(candles);
      const pts = volOk ? calcOBV(candles) : [];
      return {
        indicatorId,
        placement: "pane",
        insufficientData: volOk && pts.length === 0,
        volumeUnavailable: !volOk,
        series: [{ key: "obv", label: "OBV", color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "mfi": {
      const volOk = hasValidVolume(candles);
      const pts = volOk ? calcMFI(candles, settings.period ?? 14) : [];
      return {
        indicatorId,
        placement: "pane",
        insufficientData: volOk && pts.length === 0,
        volumeUnavailable: !volOk,
        series: [{ key: "mfi", label: `MFI(${settings.period ?? 14})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "donchian": {
      const period = Math.max(2, settings.period ?? 20);
      if (candles.length < period) {
        return { indicatorId, placement: "overlay", insufficientData: true, volumeUnavailable: false, series: [] };
      }
      const upper: IndicatorPoint[] = [];
      const mid: IndicatorPoint[] = [];
      const lower: IndicatorPoint[] = [];
      for (let i = period - 1; i < candles.length; i++) {
        let hi = -Infinity;
        let lo = Infinity;
        for (let j = i - period + 1; j <= i; j++) {
          if (candles[j].high > hi) hi = candles[j].high;
          if (candles[j].low < lo) lo = candles[j].low;
        }
        const t = candles[i].time;
        upper.push({ time: t, value: hi });
        lower.push({ time: t, value: lo });
        mid.push({ time: t, value: (hi + lo) / 2 });
      }
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: false,
        volumeUnavailable: false,
        series: [
          { key: "dc_upper", label: `DC Upper(${period})`, color: settings.upperColor ?? color, lineWidth, lineStyle, points: upper },
          { key: "dc_mid", label: "DC Mid", color: "#94a3b8", lineWidth: 1, lineStyle: "dashed", points: mid },
          { key: "dc_lower", label: `DC Lower(${period})`, color: settings.lowerColor ?? color, lineWidth, lineStyle, points: lower },
        ],
      };
    }
    case "bbw": {
      const bb = calcBollingerBands(candles, settings.period ?? 20, settings.stdDev ?? 2, source);
      const pts: IndicatorPoint[] = [];
      for (let i = 0; i < bb.middle.length; i++) {
        const m = bb.middle[i].value;
        pts.push({
          time: bb.middle[i].time,
          value: m !== 0 ? ((bb.upper[i].value - bb.lower[i].value) / m) * 100 : 0,
        });
      }
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "bbw", label: `BBW(${settings.period ?? 20})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "momentum": {
      const period = Math.max(1, settings.period ?? 10);
      const pts: IndicatorPoint[] = [];
      for (let i = period; i < candles.length; i++) {
        pts.push({
          time: candles[i].time,
          value: extractSource(candles[i], source) - extractSource(candles[i - period], source),
        });
      }
      return {
        indicatorId,
        placement: "pane",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "momentum", label: `MOM(${period})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "ad_line": {
      const volOk = hasValidVolume(candles);
      const pts: IndicatorPoint[] = [];
      if (volOk) {
        let ad = 0;
        for (const c of candles) {
          const span = c.high - c.low;
          const mfm = span !== 0 ? ((c.close - c.low) - (c.high - c.close)) / span : 0;
          ad += mfm * (c.volume ?? 0);
          pts.push({ time: c.time, value: ad });
        }
      }
      return {
        indicatorId,
        placement: "pane",
        insufficientData: volOk && pts.length === 0,
        volumeUnavailable: !volOk,
        series: [{ key: "ad_line", label: "A/D Line", color, lineWidth, lineStyle, points: pts }],
      };
    }
    case "supertrend": {
      const period = Math.max(2, settings.period ?? 10);
      const mult = settings.stdDev ?? 3;
      const atrPts = calcATR(candles, period);
      const atrMap = new Map(atrPts.map((p) => [p.time, p.value]));
      const pts: IndicatorPoint[] = [];
      let prevUpper = 0;
      let prevLower = 0;
      let trendUp = true;
      for (let i = 0; i < candles.length; i++) {
        const c = candles[i];
        const atrVal = atrMap.get(c.time);
        if (atrVal === undefined) continue;
        const hl2 = (c.high + c.low) / 2;
        let upper = hl2 + mult * atrVal;
        let lower = hl2 - mult * atrVal;
        if (pts.length > 0) {
          const prevClose = candles[i - 1].close;
          upper = upper < prevUpper || prevClose > prevUpper ? upper : prevUpper;
          lower = lower > prevLower || prevClose < prevLower ? lower : prevLower;
          if (trendUp && c.close < lower) trendUp = false;
          else if (!trendUp && c.close > upper) trendUp = true;
        }
        prevUpper = upper;
        prevLower = lower;
        pts.push({ time: c.time, value: trendUp ? lower : upper });
      }
      return {
        indicatorId,
        placement: "overlay",
        insufficientData: pts.length === 0,
        volumeUnavailable: false,
        series: [{ key: "supertrend", label: `Supertrend(${period},${mult})`, color, lineWidth, lineStyle, points: pts }],
      };
    }
    default:
      return {
        indicatorId,
        placement: "pane",
        insufficientData: true,
        volumeUnavailable: false,
        series: [],
      };
  }
}
