export interface NumericCandle {
  time: number; // Unix seconds UTC
  open: number;
  high: number;
  low: number;
  close: number;
}

/**
 * Convert standard OHLC candles into Heikin-Ashi candles without fabricating data.
 */
export function toHeikinAshi(candles: NumericCandle[]): NumericCandle[] {
  if (candles.length === 0) return [];
  const result: NumericCandle[] = [];

  for (let i = 0; i < candles.length; i++) {
    const c = candles[i];
    const haClose = (c.open + c.high + c.low + c.close) / 4;
    const haOpen =
      i === 0
        ? (c.open + c.close) / 2
        : (result[i - 1].open + result[i - 1].close) / 2;
    const haHigh = Math.max(c.high, haOpen, haClose);
    const haLow = Math.min(c.low, haOpen, haClose);

    result.push({
      time: c.time,
      open: haOpen,
      high: haHigh,
      low: haLow,
      close: haClose,
    });
  }

  return result;
}
