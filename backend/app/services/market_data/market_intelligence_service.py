"""Deterministic SMC/ICT, trend, volatility, and multi-timeframe market intelligence engine."""

from __future__ import annotations

import asyncio
import math
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

from sqlalchemy.orm import Session

from app.integrations.market_data.candle_aggregator import ensure_utc
from app.schemas.market_data import CandleOut
from app.services.market_data.market_data_service import MarketDataService


@dataclass(frozen=True)
class Bar:
    time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float | None = None


_ANALYSIS_CACHE: dict[tuple[Any, ...], dict[str, Any]] = {}
_MAX_CACHE_SIZE = 128
_SCANNER_CACHE: dict[tuple[Any, ...], tuple[float, dict[str, Any]]] = {}
_SCANNER_TTL_SEC = 15.0


def _to_bars(candles: list[CandleOut]) -> list[Bar]:
    bars: list[Bar] = []
    for c in candles:
        o, h, l, cl = float(c.open), float(c.high), float(c.low), float(c.close)
        if not (math.isfinite(o) and math.isfinite(h) and math.isfinite(l) and math.isfinite(cl)):
            continue
        vol = float(c.volume) if c.volume is not None else None
        bars.append(Bar(time=ensure_utc(c.time), open=o, high=h, low=l, close=cl, volume=vol))
    bars.sort(key=lambda b: b.time)
    return bars


def _ema(values: list[float], period: int) -> list[float]:
    if not values or period <= 0:
        return []
    k = 2.0 / (period + 1)
    out = [values[0]]
    for v in values[1:]:
        out.append(v * k + out[-1] * (1.0 - k))
    return out


def _calc_atr_series(bars: list[Bar], period: int = 14) -> list[float]:
    if len(bars) < 2:
        return []
    trs: list[float] = []
    for i in range(1, len(bars)):
        prev_c = bars[i - 1].close
        tr = max(
            bars[i].high - bars[i].low,
            abs(bars[i].high - prev_c),
            abs(bars[i].low - prev_c),
        )
        trs.append(tr)
    if len(trs) < period:
        return [sum(trs) / len(trs)] if trs else []
    atrs: list[float] = []
    cur = sum(trs[:period]) / period
    atrs.append(cur)
    for tr in trs[period:]:
        cur = (cur * (period - 1) + tr) / period
        atrs.append(cur)
    return atrs


def detect_swings(bars: list[Bar], left: int = 3, right: int = 3) -> list[dict[str, Any]]:
    """Detect confirmed swing highs/lows without look-ahead beyond bar i."""
    swings: list[dict[str, Any]] = []
    if len(bars) < left + right + 1:
        return swings

    last_high: float | None = None
    last_low: float | None = None

    for i in range(left, len(bars) - right):
        window = bars[i - left : i + right + 1]
        cur = bars[i]
        if all(cur.high >= b.high for b in window) and any(cur.high > b.high for b in window):
            label = "SH" if last_high is None else ("HH" if cur.high > last_high else "LH")
            last_high = cur.high
            swings.append(
                {
                    "index": i,
                    "type": "HIGH",
                    "label": label,
                    "price": round(cur.high, 6),
                    "timestamp": cur.time.isoformat(),
                }
            )
        if all(cur.low <= b.low for b in window) and any(cur.low < b.low for b in window):
            label = "SL" if last_low is None else ("HL" if cur.low > last_low else "LL")
            last_low = cur.low
            swings.append(
                {
                    "index": i,
                    "type": "LOW",
                    "label": label,
                    "price": round(cur.low, 6),
                    "timestamp": cur.time.isoformat(),
                }
            )
    return swings


def analyze_trend(bars: list[Bar], swings: list[dict[str, Any]], *, is_minor: bool = False) -> dict[str, Any]:
    if len(bars) < 12:
        return {
            "classification": "Short-term sideways" if is_minor else "Sideways",
            "bias": "NEUTRAL",
            "strength": 0.0,
            "hh_count": 0,
            "hl_count": 0,
            "lh_count": 0,
            "ll_count": 0,
            "evidence": ["Insufficient candle history for reliable trend classification."],
        }

    closes = [b.close for b in bars]
    ema_fast = _ema(closes, min(10 if is_minor else 20, len(closes)))
    ema_slow = _ema(closes, min(25 if is_minor else 50, len(closes)))
    fast_now, slow_now = ema_fast[-1], ema_slow[-1]
    fast_prev = ema_fast[max(0, len(ema_fast) - 5)]
    slope_pct = ((fast_now - fast_prev) / fast_prev * 100.0) if fast_prev else 0.0
    sep_pct = ((fast_now - slow_now) / slow_now * 100.0) if slow_now else 0.0

    recent_swings = swings[-8:]
    hh = sum(1 for s in recent_swings if s["label"] == "HH")
    hl = sum(1 for s in recent_swings if s["label"] == "HL")
    lh = sum(1 for s in recent_swings if s["label"] == "LH")
    ll = sum(1 for s in recent_swings if s["label"] == "LL")

    score = (hh + hl - lh - ll) * 0.8 + (1.2 if sep_pct > 0.04 else -1.2 if sep_pct < -0.04 else 0.0) + (
        0.8 if slope_pct > 0.02 else -0.8 if slope_pct < -0.02 else 0.0
    )

    if is_minor:
        if score >= 2.0:
            cls, bias = "Short-term bullish", "BULLISH"
        elif score <= -2.0:
            cls, bias = "Short-term bearish", "BEARISH"
        elif score >= 0.7:
            cls, bias = "Bullish retracement", "BULLISH"
        elif score <= -0.7:
            cls, bias = "Bearish retracement", "BEARISH"
        else:
            cls, bias = "Short-term sideways", "NEUTRAL"
    else:
        if score >= 3.2:
            cls, bias = "Strong Bullish", "BULLISH"
        elif score >= 1.6:
            cls, bias = "Bullish", "BULLISH"
        elif score >= 0.6:
            cls, bias = "Weak Bullish", "BULLISH"
        elif score <= -3.2:
            cls, bias = "Strong Bearish", "BEARISH"
        elif score <= -1.6:
            cls, bias = "Bearish", "BEARISH"
        elif score <= -0.6:
            cls, bias = "Weak Bearish", "BEARISH"
        else:
            cls, bias = "Sideways", "NEUTRAL"

    return {
        "classification": cls,
        "bias": bias,
        "strength": round(min(100.0, abs(score) * 22.0), 1),
        "hh_count": hh,
        "hl_count": hl,
        "lh_count": lh,
        "ll_count": ll,
        "evidence": [
            f"Swing counts (recent): HH={hh}, HL={hl}, LH={lh}, LL={ll}.",
            f"EMA separation: {sep_pct:+.3f}%, recent slope: {slope_pct:+.3f}%.",
        ],
    }


def detect_smc_structure(
    bars: list[Bar], swings: list[dict[str, Any]], timeframe: str, atr: float
) -> dict[str, Any]:
    events: list[dict[str, Any]] = []
    highs = [s for s in swings if s["type"] == "HIGH"]
    lows = [s for s in swings if s["type"] == "LOW"]
    trend_bias = "NEUTRAL"

    for idx in range(1, len(bars)):
        b = bars[idx]
        prior_high = next((h for h in reversed(highs) if h["index"] < idx - 2), None)
        prior_low = next((l for l in reversed(lows) if l["index"] < idx - 2), None)

        if prior_high and b.close > prior_high["price"] and bars[idx - 1].close <= prior_high["price"]:
            ev_type = "CHoCH" if trend_bias == "BEARISH" else "BOS"
            trend_bias = "BULLISH"
            events.append(
                {
                    "type": ev_type,
                    "bias": "BULLISH",
                    "price_level": prior_high["price"],
                    "timestamp": b.time.isoformat(),
                    "timeframe": timeframe,
                    "confirmation_status": "CONFIRMED",
                    "explanation": f"Candle closed above prior swing high {prior_high['price']} ({ev_type}).",
                }
            )
        if prior_low and b.close < prior_low["price"] and bars[idx - 1].close >= prior_low["price"]:
            ev_type = "CHoCH" if trend_bias == "BULLISH" else "BOS"
            trend_bias = "BEARISH"
            events.append(
                {
                    "type": ev_type,
                    "bias": "BEARISH",
                    "price_level": prior_low["price"],
                    "timestamp": b.time.isoformat(),
                    "timeframe": timeframe,
                    "confirmation_status": "CONFIRMED",
                    "explanation": f"Candle closed below prior swing low {prior_low['price']} ({ev_type}).",
                }
            )

    tol = max(atr * 0.2, 1e-8)
    eqh: list[dict[str, Any]] = []
    for i in range(1, len(highs)):
        if abs(highs[i]["price"] - highs[i - 1]["price"]) <= tol:
            eqh.append({"price": round((highs[i]["price"] + highs[i - 1]["price"]) / 2, 6), "timestamp": highs[i]["timestamp"]})

    eql: list[dict[str, Any]] = []
    for i in range(1, len(lows)):
        if abs(lows[i]["price"] - lows[i - 1]["price"]) <= tol:
            eql.append({"price": round((lows[i]["price"] + lows[i - 1]["price"]) / 2, 6), "timestamp": lows[i]["timestamp"]})

    sweeps: list[dict[str, Any]] = []
    if bars and highs:
        last_sh = highs[-1]
        for b in bars[last_sh["index"] + 1 :]:
            if b.high > last_sh["price"] and b.close < last_sh["price"]:
                sweeps.append(
                    {
                        "type": "BUY_SIDE_SWEEP",
                        "price_level": last_sh["price"],
                        "timestamp": b.time.isoformat(),
                        "explanation": f"Wick swept above swing high {last_sh['price']} and closed back below.",
                    }
                )
                break
    if bars and lows:
        last_sl = lows[-1]
        for b in bars[last_sl["index"] + 1 :]:
            if b.low < last_sl["price"] and b.close > last_sl["price"]:
                sweeps.append(
                    {
                        "type": "SELL_SIDE_SWEEP",
                        "price_level": last_sl["price"],
                        "timestamp": b.time.isoformat(),
                        "explanation": f"Wick swept below swing low {last_sl['price']} and closed back above.",
                    }
                )
                break

    return {
        "structure_events": events[-6:],
        "equal_highs": eqh[-3:],
        "equal_lows": eql[-3:],
        "liquidity_sweeps": sweeps,
        "latest_bias": trend_bias,
    }


def detect_ict_concepts(
    bars: list[Bar], swings: list[dict[str, Any]], atr: float
) -> dict[str, Any]:
    fvgs: list[dict[str, Any]] = []
    order_blocks: list[dict[str, Any]] = []

    for i in range(2, len(bars)):
        c0, c1, c2 = bars[i - 2], bars[i - 1], bars[i]
        # Bullish FVG: c0.high < c2.low
        if c0.high < c2.low and (c2.low - c0.high) > atr * 0.05:
            low_b, high_b = c0.high, c2.low
            mitigation = "UNFILLED"
            for later in bars[i + 1 :]:
                if later.low <= low_b:
                    mitigation = "FILLED"
                    break
                if later.low < high_b:
                    mitigation = "PARTIALLY_MITIGATED"
            fvgs.append(
                {
                    "type": "BULLISH_FVG",
                    "low": round(low_b, 6),
                    "high": round(high_b, 6),
                    "timestamp": c1.time.isoformat(),
                    "mitigation_status": mitigation,
                }
            )
        # Bearish FVG: c0.low > c2.high
        if c0.low > c2.high and (c0.low - c2.high) > atr * 0.05:
            low_b, high_b = c2.high, c0.low
            mitigation = "UNFILLED"
            for later in bars[i + 1 :]:
                if later.high >= high_b:
                    mitigation = "FILLED"
                    break
                if later.high > low_b:
                    mitigation = "PARTIALLY_MITIGATED"
            fvgs.append(
                {
                    "type": "BEARISH_FVG",
                    "low": round(low_b, 6),
                    "high": round(high_b, 6),
                    "timestamp": c1.time.isoformat(),
                    "mitigation_status": mitigation,
                }
            )

        # Displacement candle -> Order Block from preceding opposing candle
        body = abs(c1.close - c1.open)
        if atr > 0 and body >= atr * 1.2:
            if c1.close > c1.open and c0.close < c0.open:
                invalidated = any(later.close < c0.low for later in bars[i + 1 :])
                order_blocks.append(
                    {
                        "type": "BULLISH_OB",
                        "low": round(c0.low, 6),
                        "high": round(c0.high, 6),
                        "timestamp": c0.time.isoformat(),
                        "invalidation": round(c0.low, 6),
                        "status": "INVALIDATED" if invalidated else "ACTIVE",
                    }
                )
            elif c1.close < c1.open and c0.close > c0.open:
                invalidated = any(later.close > c0.high for later in bars[i + 1 :])
                order_blocks.append(
                    {
                        "type": "BEARISH_OB",
                        "low": round(c0.low, 6),
                        "high": round(c0.high, 6),
                        "timestamp": c0.time.isoformat(),
                        "invalidation": round(c0.high, 6),
                        "status": "INVALIDATED" if invalidated else "ACTIVE",
                    }
                )

    highs = [s for s in swings if s["type"] == "HIGH"]
    lows = [s for s in swings if s["type"] == "LOW"]
    dealing_range: dict[str, Any] | None = None
    if highs and lows and bars:
        r_high = max(h["price"] for h in highs[-3:])
        r_low = min(l["price"] for l in lows[-3:])
        if r_high > r_low:
            eq = (r_high + r_low) / 2.0
            cur = bars[-1].close
            zone = "EQUILIBRIUM"
            if cur > eq + (r_high - r_low) * 0.05:
                zone = "PREMIUM"
            elif cur < eq - (r_high - r_low) * 0.05:
                zone = "DISCOUNT"
            dealing_range = {
                "range_low": round(r_low, 6),
                "range_high": round(r_high, 6),
                "equilibrium": round(eq, 6),
                "current_zone": zone,
                "ote_bullish_zone": [
                    round(r_high - (r_high - r_low) * 0.786, 6),
                    round(r_high - (r_high - r_low) * 0.618, 6),
                ],
                "ote_bearish_zone": [
                    round(r_low + (r_high - r_low) * 0.618, 6),
                    round(r_low + (r_high - r_low) * 0.786, 6),
                ],
            }

    return {
        "fair_value_gaps": fvgs[-5:],
        "order_blocks": [ob for ob in order_blocks[-6:] if ob["status"] == "ACTIVE"][-4:],
        "premium_discount": dealing_range,
    }


def analyze_volatility(bars: list[Bar]) -> dict[str, Any]:
    if len(bars) < 15:
        return {
            "classification": "Insufficient Data",
            "atr": 0.0,
            "atr_pct": 0.0,
            "trend": "Unknown",
            "avg_body": 0.0,
            "wick_to_body_ratio": 0.0,
        }
    atrs = _calc_atr_series(bars, 14)
    cur_atr = atrs[-1] if atrs else 0.0
    cur_price = bars[-1].close or 1.0
    atr_pct = (cur_atr / cur_price) * 100.0

    # Percentile of current ATR vs historical ATR window
    sorted_atrs = sorted(atrs)
    rank = sum(1 for a in sorted_atrs if a <= cur_atr) / len(sorted_atrs)
    if rank >= 0.9:
        cls = "Extreme Volatility"
    elif rank >= 0.7:
        cls = "High Volatility"
    elif rank >= 0.3:
        cls = "Normal Volatility"
    elif rank >= 0.12:
        cls = "Low Volatility"
    else:
        cls = "Very Low Volatility"

    prev_atr = atrs[max(0, len(atrs) - 6)]
    if cur_atr > prev_atr * 1.12:
        v_trend = "Increasing"
    elif cur_atr < prev_atr * 0.88:
        v_trend = "Decreasing"
    else:
        v_trend = "Stable"

    recent = bars[-20:]
    bodies = [abs(b.close - b.open) for b in recent]
    wicks = [(b.high - b.low) - abs(b.close - b.open) for b in recent]
    avg_body = sum(bodies) / len(bodies)
    avg_wick = sum(wicks) / len(wicks)
    ratio = (avg_wick / avg_body) if avg_body > 1e-12 else 0.0

    return {
        "classification": cls,
        "atr": round(cur_atr, 6),
        "atr_pct": round(atr_pct, 4),
        "trend": v_trend,
        "percentile": round(rank * 100.0, 1),
        "avg_body": round(avg_body, 6),
        "wick_to_body_ratio": round(ratio, 2),
    }


def detect_support_resistance(
    bars: list[Bar], swings: list[dict[str, Any]], timeframe: str, atr: float
) -> list[dict[str, Any]]:
    if not bars or not swings:
        return []
    tol = max(atr * 0.45, 1e-8)
    clusters: list[dict[str, Any]] = []

    for s in swings:
        p = s["price"]
        kind = "RESISTANCE" if s["type"] == "HIGH" else "SUPPORT"
        matched = next((c for c in clusters if abs(c["mid"] - p) <= tol), None)
        if matched:
            matched["prices"].append(p)
            matched["mid"] = sum(matched["prices"]) / len(matched["prices"])
            matched["reactions"] += 1
        else:
            clusters.append({"kind": kind, "mid": p, "prices": [p], "reactions": 1})

    cur = bars[-1].close
    zones: list[dict[str, Any]] = []
    for c in sorted(clusters, key=lambda x: x["reactions"], reverse=True)[:6]:
        lo, hi = min(c["prices"]) - tol * 0.25, max(c["prices"]) + tol * 0.25
        if lo <= cur <= hi:
            state = "TESTING"
        elif abs(cur - c["mid"]) <= tol * 1.4:
            state = "APPROACHING"
        elif c["kind"] == "RESISTANCE" and cur > hi:
            state = "BREAKING"
        elif c["kind"] == "SUPPORT" and cur < lo:
            state = "BREAKING"
        else:
            state = "HOLDING"
        zones.append(
            {
                "zone_type": c["kind"],
                "low": round(lo, 6),
                "high": round(hi, 6),
                "mid": round(c["mid"], 6),
                "timeframe": timeframe,
                "reactions": c["reactions"],
                "strength": "STRONG" if c["reactions"] >= 3 else "MODERATE" if c["reactions"] == 2 else "MINOR",
                "price_relation": state,
            }
        )
    return zones


def classify_market_condition(
    major_trend: dict[str, Any], minor_trend: dict[str, Any], volatility: dict[str, Any], bars: list[Bar]
) -> dict[str, Any]:
    if len(bars) < 20:
        return {
            "condition": "Unclear / Insufficient Data",
            "evidence": ["Fewer than 20 historical candles loaded."],
        }
    v_cls = volatility["classification"]
    v_trend = volatility["trend"]
    maj = major_trend["bias"]
    min_b = minor_trend["bias"]
    strength = major_trend["strength"]

    if v_cls in {"Extreme Volatility", "High Volatility"} and v_trend == "Increasing":
        cond = "Volatility Expansion"
    elif v_cls in {"Very Low Volatility", "Low Volatility"} and maj == "NEUTRAL":
        cond = "Consolidating"
    elif maj != "NEUTRAL" and maj == min_b and strength >= 55:
        cond = "Strong Trending"
    elif maj != "NEUTRAL" and min_b != "NEUTRAL" and maj != min_b:
        cond = "Reversal Attempt" if minor_trend["strength"] >= 50 else "Trending"
    elif maj != "NEUTRAL":
        cond = "Trending"
    else:
        cond = "Ranging"

    return {
        "condition": cond,
        "evidence": [
            f"Major trend: {major_trend['classification']} (strength {strength}%).",
            f"Minor trend: {minor_trend['classification']}.",
            f"Volatility: {v_cls} ({v_trend}).",
        ],
    }


def analyze_bars(
    *,
    symbol: str,
    market_type: str,
    timeframe: str,
    bars: list[Bar],
    htf_bars: list[Bar] | None = None,
    htf_timeframe: str | None = None,
    mtf_summaries: list[dict[str, Any]] | None = None,
    is_stale: bool = False,
) -> dict[str, Any]:
    """Run deterministic SMC/ICT/Trend/Volatility intelligence strictly on supplied bars."""
    missing_data: list[str] = []
    if len(bars) < 20:
        missing_data.append("Insufficient historical candles (<20 bars) for full structure analysis.")
    volume_available = any((b.volume or 0.0) > 0 for b in bars)
    if not volume_available:
        missing_data.append("Reliable volume data is unavailable for this instrument/source.")
    if is_stale:
        missing_data.append("Market feed is currently stale or delayed.")

    swings = detect_swings(bars)
    htf_swings = detect_swings(htf_bars) if htf_bars else swings
    major_trend = analyze_trend(htf_bars or bars, htf_swings, is_minor=False)
    minor_trend = analyze_trend(bars[-35:] if len(bars) > 35 else bars, swings, is_minor=True)

    volatility = analyze_volatility(bars)
    atr = volatility["atr"] or (abs(bars[-1].high - bars[-1].low) if bars else 0.0)
    smc = detect_smc_structure(bars, swings, timeframe, atr)
    ict = detect_ict_concepts(bars, swings, atr)
    sr_zones = detect_support_resistance(bars, swings, timeframe, atr)
    condition = classify_market_condition(major_trend, minor_trend, volatility, bars)

    conflicts: list[str] = []
    if major_trend["bias"] != "NEUTRAL" and minor_trend["bias"] != "NEUTRAL" and major_trend["bias"] != minor_trend["bias"]:
        conflicts.append(
            f"Major trend ({major_trend['classification']}) conflicts with minor trend ({minor_trend['classification']})."
        )

    confidence = "LOW" if missing_data or len(bars) < 30 else ("MEDIUM" if conflicts else "HIGH")

    maj_txt = major_trend["classification"]
    min_txt = minor_trend["classification"]
    if major_trend["bias"] == "BULLISH" and minor_trend["bias"] == "BEARISH":
        bias_summary = "Bullish on the higher timeframe; potential bearish pullback on the lower timeframe."
    elif major_trend["bias"] == "BEARISH" and minor_trend["bias"] == "BULLISH":
        bias_summary = "Bearish on the higher timeframe; potential bullish retracement on the lower timeframe."
    elif major_trend["bias"] == minor_trend["bias"] and major_trend["bias"] != "NEUTRAL":
        bias_summary = f"Aligned {major_trend['bias'].lower()} bias across major and minor structure."
    else:
        bias_summary = "Neutral / ranging structure without clear directional alignment."

    latest_struct = smc["structure_events"][-1] if smc["structure_events"] else None
    struct_line = (
        f"Latest {latest_struct['type']} ({latest_struct['bias']}) at {latest_struct['price_level']}."
        if latest_struct
        else "No confirmed BOS or CHoCH break detected in the loaded window."
    )
    fvg_count = len(ict["fair_value_gaps"])
    ob_count = len(ict["order_blocks"])

    explanation = {
        "market_overview": f"{symbol} ({market_type} · {timeframe}) shows {maj_txt.lower()} major structure with {condition['condition'].lower()} conditions.",
        "major_trend": f"{maj_txt} (strength {major_trend['strength']}%).",
        "minor_trend": f"{min_txt}.",
        "market_structure": struct_line,
        "smc_analysis": f"Detected {len(smc['equal_highs'])} EQH, {len(smc['equal_lows'])} EQL, and {len(smc['liquidity_sweeps'])} liquidity sweep(s).",
        "ict_analysis": f"Identified {fvg_count} Fair Value Gap(s) and {ob_count} active Order Block(s)."
        + (
            f" Price is currently in {ict['premium_discount']['current_zone']} relative to dealing range {ict['premium_discount']['range_low']}–{ict['premium_discount']['range_high']}."
            if ict["premium_discount"]
            else ""
        ),
        "volatility": f"{volatility['classification']} (ATR={volatility['atr']}, {volatility['atr_pct']}% of price, trend: {volatility['trend']}).",
        "market_condition": condition["condition"],
        "overall_bias": bias_summary,
        "why": " ".join(major_trend["evidence"] + condition["evidence"]),
        "risk_observations": "Educational technical explanation derived strictly from historical OHLC data. Not financial advice or a guaranteed trade signal.",
    }

    return {
        "symbol": symbol,
        "market_type": market_type,
        "timeframe": timeframe,
        "htf_timeframe": htf_timeframe or timeframe,
        "candle_count": len(bars),
        "volume_available": volume_available,
        "is_stale": is_stale,
        "analyzed_at": datetime.now(timezone.utc).isoformat(),
        "confidence": confidence,
        "missing_data": missing_data,
        "conflicting_signals": conflicts,
        "major_trend": major_trend,
        "minor_trend": minor_trend,
        "market_condition": condition,
        "volatility": volatility,
        "smc": smc,
        "ict": ict,
        "swings": swings[-12:],
        "support_resistance": sr_zones,
        "multi_timeframe": mtf_summaries or [],
        "explanation": explanation,
    }


class MarketIntelligenceService:
    """Fetches real asset candles across supported timeframes and caches deterministic analysis."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.market_data = MarketDataService(db)

    async def analyze_asset(
        self,
        *,
        asset_id: int,
        market_type: str,
        timeframe: str = "1m",
        limit: int = 120,
        include_mtf: bool = True,
    ) -> dict[str, Any]:
        candle_resp = await self.market_data.get_historical_candles(
            asset_id, timeframe=timeframe, market_type=market_type, limit=limit
        )
        bars = _to_bars(candle_resp.candles)
        asset_obj = self.market_data.repo.get_asset_by_id(asset_id)
        supported_tfs = list((asset_obj.supported_timeframes if asset_obj else None) or [])

        last_key = (
            asset_id,
            market_type,
            timeframe,
            len(bars),
            bars[-1].time.isoformat() if bars else "",
            bars[-1].close if bars else 0.0,
        )
        cached = _ANALYSIS_CACHE.get(last_key)
        if cached is not None:
            return cached

        # Pick higher timeframe from supported_timeframes if available
        htf_candidates = [tf for tf in ("4h", "1h", "15m", "5m") if tf in supported_tfs and tf != timeframe]
        htf_tf = htf_candidates[0] if htf_candidates else None
        htf_bars: list[Bar] | None = None
        if htf_tf:
            try:
                htf_resp = await self.market_data.get_historical_candles(
                    asset_id, timeframe=htf_tf, market_type=market_type, limit=80
                )
                htf_bars = _to_bars(htf_resp.candles)
            except Exception:  # noqa: BLE001
                htf_bars = None

        mtf_summaries: list[dict[str, Any]] = []
        if include_mtf:
            for tf in [t for t in ("4h", "1h", "15m", "5m", "1m") if t in supported_tfs][:4]:
                if tf == timeframe:
                    tf_bars = bars
                elif tf == htf_tf and htf_bars is not None:
                    tf_bars = htf_bars
                else:
                    try:
                        tf_resp = await self.market_data.get_historical_candles(
                            asset_id, timeframe=tf, market_type=market_type, limit=60
                        )
                        tf_bars = _to_bars(tf_resp.candles)
                    except Exception:  # noqa: BLE001
                        tf_bars = []
                if tf_bars:
                    tf_swings = detect_swings(tf_bars)
                    tf_trend = analyze_trend(tf_bars, tf_swings, is_minor=(tf in {"1m", "5m"}))
                    mtf_summaries.append(
                        {
                            "timeframe": tf,
                            "classification": tf_trend["classification"],
                            "bias": tf_trend["bias"],
                            "candle_count": len(tf_bars),
                        }
                    )

        result = analyze_bars(
            symbol=candle_resp.symbol,
            market_type=candle_resp.market_type,
            timeframe=timeframe,
            bars=bars,
            htf_bars=htf_bars,
            htf_timeframe=htf_tf,
            mtf_summaries=mtf_summaries,
            is_stale=(candle_resp.status == "STALE"),
        )
        if len(_ANALYSIS_CACHE) >= _MAX_CACHE_SIZE:
            _ANALYSIS_CACHE.clear()
        _ANALYSIS_CACHE[last_key] = result
        return result


def classify_confluence(analysis: dict[str, Any]) -> tuple[str, list[str]]:
    """Classify multi-factor analytical confluence without implying win probability."""
    if analysis.get("candle_count", 0) < 20 or analysis.get("is_stale"):
        return "Insufficient Data", analysis.get("missing_data", []) or [
            "Insufficient or stale candle history."
        ]

    maj = analysis["major_trend"]["bias"]
    min_b = analysis["minor_trend"]["bias"]
    smc_events = analysis["smc"]["structure_events"]
    fvgs = analysis["ict"]["fair_value_gaps"]
    obs = analysis["ict"]["order_blocks"]
    reasons: list[str] = []

    if maj != "NEUTRAL" and min_b != "NEUTRAL" and maj != min_b:
        reasons.append(f"Major ({maj}) and Minor ({min_b}) trends conflict.")
        if smc_events:
            reasons.append(f"Latest structure event: {smc_events[-1]['type']} ({smc_events[-1]['bias']}).")
        return "Conflicting Signals", reasons

    score = 0
    if maj != "NEUTRAL" and maj == min_b:
        score += 2
        reasons.append(f"Major and Minor trends align ({maj}).")
    if smc_events and smc_events[-1]["bias"] == maj:
        score += 1
        reasons.append(f"Confirmed {smc_events[-1]['type']} supports {maj.lower()} structure.")
    if fvgs or obs:
        score += 1
        reasons.append(f"Active imbalance/order zones detected (FVG={len(fvgs)}, OB={len(obs)}).")

    if score >= 4:
        return "Strong Confluence", reasons
    if score >= 2:
        return "Moderate Confluence", reasons
    return "Weak Confluence", reasons or ["Neutral or sideways conditions."]


class MarketScannerService:
    """Bounded-concurrency multi-asset market scanner reusing MarketIntelligenceService."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.intel = MarketIntelligenceService(db)

    async def scan_markets(
        self,
        *,
        timeframe: str = "1m",
        category: str | None = None,
        market_type: str | None = None,
        limit_assets: int = 20,
    ) -> dict[str, Any]:
        cache_key = (timeframe, category or "ALL", market_type or "ALL", limit_assets)
        now_mono = time.monotonic()
        cached = _SCANNER_CACHE.get(cache_key)
        if cached and (now_mono - cached[0]) <= _SCANNER_TTL_SEC:
            return cached[1]

        assets = self.intel.market_data.repo.list_assets(
            category=category if category and category != "ALL" else None,
            market_type=market_type if market_type and market_type != "ALL" else None,
        )
        tradable = [a for a in assets if a.is_active][:limit_assets]
        sem = asyncio.Semaphore(4)

        async def _scan_one(asset_obj: Any) -> dict[str, Any]:
            cat_code = asset_obj.category.code if asset_obj.category else "UNKNOWN"
            if not asset_obj.is_tradable:
                return {
                    "asset_id": asset_obj.id,
                    "symbol": asset_obj.symbol,
                    "display_name": asset_obj.display_name,
                    "category_code": cat_code,
                    "market_type": asset_obj.market_type,
                    "timeframe": timeframe,
                    "major_trend": "Unavailable",
                    "minor_trend": "Unavailable",
                    "structure": "None",
                    "smc_events_count": 0,
                    "ict_summary": "Feed unavailable",
                    "volatility": "Insufficient Data",
                    "market_condition": "Unclear",
                    "confluence": "Insufficient Data",
                    "confluence_reasons": ["No active authorized feed for this instrument."],
                    "explanation": "Feed unavailable or instrument disabled.",
                    "is_stale": True,
                    "analyzed_at": datetime.now(timezone.utc).isoformat(),
                }
            async with sem:
                try:
                    analysis = await asyncio.wait_for(
                        self.intel.analyze_asset(
                            asset_id=asset_obj.id,
                            market_type=asset_obj.market_type,
                            timeframe=timeframe,
                            limit=100,
                            include_mtf=False,
                        ),
                        timeout=4.0,
                    )
                    conf_label, conf_reasons = classify_confluence(analysis)
                    events = analysis["smc"]["structure_events"]
                    latest_struct = events[-1]["type"] if events else "None"
                    smc_cnt = (
                        len(events)
                        + len(analysis["smc"]["equal_highs"])
                        + len(analysis["smc"]["equal_lows"])
                        + len(analysis["smc"]["liquidity_sweeps"])
                    )
                    fvg_cnt = len(analysis["ict"]["fair_value_gaps"])
                    ob_cnt = len(analysis["ict"]["order_blocks"])
                    ict_parts = []
                    if fvg_cnt:
                        ict_parts.append(f"{fvg_cnt} FVG")
                    if ob_cnt:
                        ict_parts.append(f"{ob_cnt} OB")
                    if analysis["ict"]["premium_discount"]:
                        ict_parts.append(analysis["ict"]["premium_discount"]["current_zone"])
                    return {
                        "asset_id": asset_obj.id,
                        "symbol": asset_obj.symbol,
                        "display_name": asset_obj.display_name,
                        "category_code": cat_code,
                        "market_type": asset_obj.market_type,
                        "timeframe": timeframe,
                        "major_trend": analysis["major_trend"]["classification"],
                        "minor_trend": analysis["minor_trend"]["classification"],
                        "structure": latest_struct,
                        "smc_events_count": smc_cnt,
                        "ict_summary": ", ".join(ict_parts) or "None",
                        "volatility": analysis["volatility"]["classification"],
                        "market_condition": analysis["market_condition"]["condition"],
                        "confluence": conf_label,
                        "confluence_reasons": conf_reasons,
                        "explanation": analysis["explanation"]["market_overview"],
                        "is_stale": analysis["is_stale"],
                        "analyzed_at": analysis["analyzed_at"],
                    }
                except Exception:  # noqa: BLE001
                    return {
                        "asset_id": asset_obj.id,
                        "symbol": asset_obj.symbol,
                        "display_name": asset_obj.display_name,
                        "category_code": cat_code,
                        "market_type": asset_obj.market_type,
                        "timeframe": timeframe,
                        "major_trend": "Unavailable",
                        "minor_trend": "Unavailable",
                        "structure": "None",
                        "smc_events_count": 0,
                        "ict_summary": "Unavailable",
                        "volatility": "Insufficient Data",
                        "market_condition": "Unclear",
                        "confluence": "Insufficient Data",
                        "confluence_reasons": ["Market data unavailable."],
                        "explanation": "Unable to retrieve live historical candles.",
                        "is_stale": True,
                        "analyzed_at": datetime.now(timezone.utc).isoformat(),
                    }

        rows = [await _scan_one(a) for a in tradable]
        bullish = sum(1 for r in rows if "Bullish" in r["major_trend"])
        bearish = sum(1 for r in rows if "Bearish" in r["major_trend"])
        sideways = sum(1 for r in rows if r["major_trend"] == "Sideways")
        high_vol = sum(
            1 for r in rows if r["volatility"] in {"High Volatility", "Extreme Volatility"}
        )
        events_total = sum(r["smc_events_count"] for r in rows)

        payload = {
            "total_assets": len(assets),
            "analyzed_count": len(rows),
            "bullish_count": bullish,
            "bearish_count": bearish,
            "sideways_count": sideways,
            "high_volatility_count": high_vol,
            "recent_events_count": events_total,
            "timeframe": timeframe,
            "scanned_at": datetime.now(timezone.utc).isoformat(),
            "items": rows,
        }
        _SCANNER_CACHE[cache_key] = (now_mono, payload)
        return payload
