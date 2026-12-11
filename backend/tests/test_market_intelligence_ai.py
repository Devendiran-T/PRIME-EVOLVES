"""Deterministic unit and API tests for AI Market Intelligence & SMC/ICT engine (synthetic fixtures)."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from decimal import Decimal
from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.integrations.market_data.base_provider import StandardizedCandle
from app.integrations.market_data.crypto.adapter import CoinbasePublicCryptoProvider
from app.services.authentication.auth_service import login_attempt_tracker
from app.services.market_data.market_intelligence_service import Bar, analyze_bars


def _make_bars(closes: list[float], *, spread: float = 0.4, volume: float | None = 100.0) -> list[Bar]:
    start = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
    bars: list[Bar] = []
    for i, c in enumerate(closes):
        o = closes[i - 1] if i > 0 else c - 0.1
        hi = max(o, c) + spread
        lo = min(o, c) - spread
        bars.append(Bar(time=start + timedelta(minutes=i), open=o, high=hi, low=lo, close=c, volume=volume))
    return bars


def test_bullish_bearish_sideways_and_conflicting_mtf_classification() -> None:
    # Synthetic bullish series with pullback swings
    bull_closes = [100 + i * 0.6 + (1.2 if i % 5 == 0 else -0.4 if i % 5 == 2 else 0.0) for i in range(55)]
    bull = analyze_bars(symbol="SYNTH", market_type="LIVE", timeframe="15m", bars=_make_bars(bull_closes))
    assert bull["major_trend"]["bias"] == "BULLISH"
    assert "Bullish" in bull["major_trend"]["classification"]

    # Synthetic bearish series
    bear_closes = [150 - i * 0.6 + (-1.2 if i % 5 == 0 else 0.4 if i % 5 == 2 else 0.0) for i in range(55)]
    bear = analyze_bars(symbol="SYNTH", market_type="LIVE", timeframe="15m", bars=_make_bars(bear_closes))
    assert bear["major_trend"]["bias"] == "BEARISH"

    # Sideways oscillation
    side_closes = [100 + (0.4 if i % 2 == 0 else -0.4) for i in range(55)]
    side = analyze_bars(symbol="SYNTH", market_type="LIVE", timeframe="5m", bars=_make_bars(side_closes, spread=0.2))
    assert side["major_trend"]["classification"] == "Sideways"

    # Major bullish HTF + minor bearish pullback LTF
    ltf_pullback = bull_closes[:35] + [bull_closes[34] - i * 0.9 for i in range(1, 20)]
    conflict = analyze_bars(
        symbol="SYNTH",
        market_type="LIVE",
        timeframe="1m",
        bars=_make_bars(ltf_pullback),
        htf_bars=_make_bars(bull_closes),
        htf_timeframe="1h",
    )
    assert conflict["major_trend"]["bias"] == "BULLISH"
    assert conflict["minor_trend"]["bias"] == "BEARISH"
    assert len(conflict["conflicting_signals"]) >= 1


def test_ict_fvg_ob_premium_discount_and_data_limitations() -> None:
    start = datetime(2026, 12, 11, 10, 0, tzinfo=timezone.utc)
    # Construct explicit swing low + swing high + 3-candle bullish FVG + displacement OB
    seq = [100 + i * 0.3 for i in range(10)] + [103 - i * 0.4 for i in range(6)] + [101 + i * 0.3 for i in range(9)]
    bars = _make_bars(seq, spread=0.2, volume=None)
    bars.append(Bar(time=start + timedelta(minutes=25), open=105.0, high=105.2, low=104.7, close=104.8, volume=None))
    bars.append(Bar(time=start + timedelta(minutes=26), open=104.8, high=108.5, low=104.8, close=108.4, volume=None))
    bars.append(Bar(time=start + timedelta(minutes=27), open=108.4, high=109.2, low=107.8, close=109.0, volume=None))
    bars.extend(_make_bars([109.0 + i * 0.1 for i in range(10)], spread=0.2, volume=None))
    for k in range(28, len(bars)):
        bars[k] = Bar(
            time=start + timedelta(minutes=k),
            open=bars[k].open,
            high=bars[k].high,
            low=bars[k].low,
            close=bars[k].close,
            volume=None,
        )

    res = analyze_bars(
        symbol="SYNTH",
        market_type="OTC",
        timeframe="1m",
        bars=bars,
        is_stale=True,
    )
    assert res["volume_available"] is False
    assert res["is_stale"] is True
    assert len(res["missing_data"]) >= 2
    assert any(f["type"] == "BULLISH_FVG" for f in res["ict"]["fair_value_gaps"])
    assert res["ict"]["premium_discount"] is not None

    # Insufficient candles (<20)
    insuff = analyze_bars(symbol="SYNTH", market_type="LIVE", timeframe="1m", bars=bars[:10])
    assert insuff["market_condition"]["condition"] == "Unclear / Insufficient Data"
    assert insuff["confidence"] == "LOW"


def test_chart_analysis_endpoint_live_vs_otc(client: TestClient) -> None:
    login_attempt_tracker._failures.clear()
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "full_name": "AI Analyst",
            "email": "aianalyst@example.com",
            "password": "StrongPass!123",
            "confirm_password": "StrongPass!123",
            "country": "United Kingdom",
            "terms_accepted": True,
        },
    )
    assert reg.status_code == 201
    tok = reg.json()["dev_verification_token"]
    assert client.post("/api/v1/auth/verify-email", json={"token": tok}).status_code == 200
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "aianalyst@example.com", "password": "StrongPass!123"},
    )
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    assets = client.get("/api/v1/markets/assets").json()["items"]
    btc = next(a for a in assets if a["symbol"] == "BTC/USD")

    now = datetime.now(timezone.utc)
    fake_candles = [
        StandardizedCandle(
            symbol="BTC/USD",
            category="CRYPTO",
            market_type="LIVE",
            provider="crypto_primary",
            timeframe="1m",
            time=now - timedelta(minutes=60 - i),
            open=Decimal(str(94000 + i * 10)),
            high=Decimal(str(94020 + i * 10)),
            low=Decimal(str(93990 + i * 10)),
            close=Decimal(str(94015 + i * 10)),
            volume=Decimal("12.5"),
        )
        for i in range(60)
    ]
    with patch.object(CoinbasePublicCryptoProvider, "get_historical_candles", new=AsyncMock(return_value=fake_candles)):
        resp = client.get(
            f"/api/v1/chart/analysis/{btc['id']}",
            params={"market_type": "LIVE", "timeframe": "1m"},
            headers=headers,
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["symbol"] == "BTC/USD"
        assert data["market_type"] == "LIVE"
        assert data["candle_count"] == 60
        assert "explanation" in data

        # Verify scanner endpoint isolates LIVE vs OTC
        scan = client.get(
            "/api/v1/chart/scanner",
            params={"timeframe": "1m", "category": "CRYPTO", "market_type": "LIVE", "limit_assets": 4},
            headers=headers,
        )
        assert scan.status_code == 200, scan.text
        scan_data = scan.json()
        assert scan_data["analyzed_count"] >= 1
        assert all(item["market_type"] == "LIVE" for item in scan_data["items"])
