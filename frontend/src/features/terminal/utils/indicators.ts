import type {
  IndicatorCategory,
  IndicatorDefinition,
} from "../types/terminal";

export const INDICATOR_CATEGORIES: IndicatorCategory[] = [
  "Trend",
  "Momentum",
  "Volatility",
  "Volume",
  "Trend Strength",
  "Other",
];

export const PLANNED_INDICATORS: IndicatorDefinition[] = [
  { id: "sma", name: "Simple Moving Average", shortName: "SMA", category: "Trend", description: "Equal-weighted moving average over N periods." },
  { id: "ema", name: "Exponential Moving Average", shortName: "EMA", category: "Trend", description: "Weighted moving average emphasizing recent prices." },
  { id: "wma", name: "Weighted Moving Average", shortName: "WMA", category: "Trend", description: "Linearly weighted price average." },
  { id: "vwap", name: "Volume Weighted Average Price", shortName: "VWAP", category: "Trend", description: "Intraday benchmark weighted by volume." },
  { id: "ichimoku", name: "Ichimoku Cloud", shortName: "ICHIMOKU", category: "Trend", description: "Multi-line trend and support/resistance cloud." },
  { id: "supertrend", name: "Supertrend", shortName: "ST", category: "Trend", description: "ATR-based trailing trend direction overlay." },

  { id: "rsi", name: "Relative Strength Index", shortName: "RSI", category: "Momentum", description: "Oscillator measuring speed and magnitude of price moves." },
  { id: "macd", name: "MACD", shortName: "MACD", category: "Momentum", description: "Moving average convergence/divergence histogram." },
  { id: "stochastic", name: "Stochastic Oscillator", shortName: "STOCH", category: "Momentum", description: "Closing price relative to high-low range." },
  { id: "cci", name: "Commodity Channel Index", shortName: "CCI", category: "Momentum", description: "Statistical variation from average price." },
  { id: "roc", name: "Rate of Change", shortName: "ROC", category: "Momentum", description: "Percentage price change over N periods." },
  { id: "momentum", name: "Momentum", shortName: "MOM", category: "Momentum", description: "Net price change over N periods." },

  { id: "bollinger", name: "Bollinger Bands", shortName: "BB", category: "Volatility", description: "Standard deviation bands around a moving average." },
  { id: "atr", name: "Average True Range", shortName: "ATR", category: "Volatility", description: "Market volatility range indicator." },
  { id: "keltner", name: "Keltner Channels", shortName: "KC", category: "Volatility", description: "ATR-based volatility envelopes." },
  { id: "donchian", name: "Donchian Channels", shortName: "DC", category: "Volatility", description: "Highest-high and lowest-low price channels." },
  { id: "bbw", name: "Bollinger Band Width", shortName: "BBW", category: "Volatility", description: "Percentage width between upper and lower Bollinger Bands." },

  { id: "volume", name: "Volume", shortName: "VOL", category: "Volume", description: "Bar-by-bar traded volume histogram." },
  { id: "obv", name: "On-Balance Volume", shortName: "OBV", category: "Volume", description: "Cumulative volume flow indicator." },
  { id: "mfi", name: "Money Flow Index", shortName: "MFI", category: "Volume", description: "Volume-weighted RSI oscillator." },
  { id: "ad_line", name: "Accumulation/Distribution", shortName: "A/D", category: "Volume", description: "Cumulative volume-flow pressure indicator." },

  { id: "adx", name: "Average Directional Index", shortName: "ADX", category: "Trend Strength", description: "Quantifies trend strength regardless of direction." },
  { id: "psar", name: "Parabolic SAR", shortName: "PSAR", category: "Trend Strength", description: "Trailing stop and reversal dots." },

  { id: "williams_r", name: "Williams %R", shortName: "%R", category: "Other", description: "Momentum oscillator comparing close to high-low range." },
  { id: "awesome", name: "Awesome Oscillator", shortName: "AO", category: "Other", description: "Market momentum histogram." },
];
