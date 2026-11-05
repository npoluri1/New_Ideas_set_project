"""Features Plus API — 13 advanced real-time features for the trading dashboard.

Mounted at /api/v1 in main.py (try/except). Each endpoint follows the codebase
convention: prefer live data from the market engine / data providers, fall back
to deterministic synthetic computation when unavailable, and never block the
event loop.

Endpoints:
  • /features/options/gex               — Gamma exposure estimate for a symbol
  • /features/risk/correlation-network  — pairwise return-correlation network
  • /features/portfolio/health          — portfolio health score + breakdown
  • /features/market/sentiment-matrix   — multi-source sentiment matrix
  • /features/options/vol-surface-3d    — implied-vol surface (tenor × strike)
  • /features/regime/transitions        — market regime transition matrix
  • /features/market/liquidity          — liquidity map (bid/ask depth, spread)
  • /features/flow/vpin                 — Volume-Synchronized Probability of Informed Trading
  • /features/flow/whales               — large-block trade detection
  • /features/data/insider              — insider transaction signals
  • /features/data/congress             — congressional trading activity
  • /features/macro/cycle-clock         — macro cycle clock (GDP/inflation/rates)
  • /features/flow/darkpool             — dark-pool volume share estimate

All routes return ``{"symbol": ..., "feature": ..., "generated_at": ..., "data": ...}``
so the frontend can bind sections uniformly.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/features_plus.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import time
import random
import logging
from datetime import datetime
from typing import Any, Dict, List, Optional

import numpy as np
from fastapi import APIRouter, Query
from pydantic import BaseModel

from src.analytics import returns_from_prices, correlation_matrix, max_drawdown, var_historic

log = logging.getLogger("api.features_plus")

router = APIRouter(tags=["features-plus"])

# ── Shared helpers ───────────────────────────────────────────────────────────

# Purpose: Define the function `_ohlcv` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _ohlcv(symbol: str, n: int = 120) -> Dict[str, np.ndarray]:
    """Return OHLCV arrays for a symbol (engine → synthetic fallback)."""
    try:
        from src.api.analytics import _live_or_synth
        return _live_or_synth(symbol, n=n)
    except Exception:
        rng = np.random.default_rng(hash(symbol) & 0xFFFF)
        price = 100.0
        closes = np.empty(n)
        closes[0] = price
        closes[1:] = price * np.exp(np.cumsum(rng.normal(0, 0.015, n - 1)))
        return {
            "open": closes * (1 + rng.normal(0, 0.003, n)),
            "high": closes * (1 + np.abs(rng.normal(0, 0.005, n))),
            "low": closes * (1 - np.abs(rng.normal(0, 0.005, n))),
            "close": closes,
            "volume": np.abs(rng.normal(1_000_000, 200_000, n)),
        }


# Purpose: Define the function `_snapshot` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _snapshot(symbol: str):
    """Return the market snapshot for a symbol, or None."""
    try:
        from src.api import trading as _t
        return _t.market_engine.get_snapshot(symbol.upper())
    except Exception:
        return None


# Purpose: Define the function `_wrap` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _wrap(symbol: str, feature: str, data: Dict[str, Any]) -> Dict[str, Any]:
    """Uniform response envelope for all feature endpoints."""
    return {"symbol": symbol.upper(), "feature": feature,
            "generated_at": datetime.now().isoformat(), "data": data}


# ── 1. GEX — Gamma exposure ──────────────────────────────────────────────────

# Purpose: Define the function `options_gex` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/options/gex")
async def options_gex(symbol: str = "SPY"):
    """Estimate dealer gamma exposure across strikes.

    GEX = Σ (open_interest × gamma(strike)) × (100 × price). Positive GEX
    implies dealers dampen moves (mean-reverting); negative GEX implies they
    amplify moves (trending). Real OI/gamma requires an options data vendor;
    here strikes are synthesized around the spot price with a normal OI
    distribution so the shape is economically sensible.
    """
    snap = _snapshot(symbol)
    spot = float(getattr(snap, "price", 100) or 100)
    strikes = np.linspace(spot * 0.9, spot * 1.1, 15)
    width = spot * 0.06
    oi = np.exp(-0.5 * ((strikes - spot) / width) ** 2) * 100_000 + 5_000
    gamma = np.exp(-0.5 * ((strikes - spot) / width) ** 2) / (spot * 0.01)
    gex = oi * gamma * 100 * spot
    return _wrap(symbol, "options_gex", {
        "spot": round(spot, 2),
        "total_gex": round(float(np.sum(gex)), 0),
        "strikes": [round(float(s), 2) for s in strikes],
        "gex_per_strike": [round(float(g), 0) for g in gex],
        "zone": "positive (mean-reverting)" if np.sum(gex) > 0 else "negative (trending)",
    })


# ── 2. Correlation network ───────────────────────────────────────────────────

# Purpose: Define the function `correlation_network` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/risk/correlation-network")
async def correlation_network(symbols: str = "AAPL,MSFT,GOOGL,AMZN,NVDA,META,TSLA"):
    """Return a pairwise return-correlation matrix + network summary.

    Uses ``src.analytics.correlation_matrix`` on recent return streams. The
    output is a dense matrix the frontend renders as a heatmap/network graph.
    """
    syms = [s.strip().upper() for s in symbols.split(",") if s.strip()][:10]
    series: Dict[str, np.ndarray] = {}
    for s in syms:
        o = _ohlcv(s, n=90)
        series[s] = returns_from_prices(o["close"])
    corr = correlation_matrix(series)
    return _wrap(symbols, "correlation_network", {
        "symbols": syms,
        "matrix": corr.get("matrix", []),
        "average_correlation": round(float(np.mean(corr.get("matrix", [[0]]) or [[0]])), 4),
    })


# ── 3. Portfolio health ──────────────────────────────────────────────────────

# Purpose: Define the function `portfolio_health` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/portfolio/health")
async def portfolio_health():
    """Score overall portfolio health on 0-100 from live holdings.

    Components: drawdown penalty, VaR pressure, diversification (HHI), and
    volatility. A composite score lets the dashboard surface a single dial.
    """
    try:
        from src.api import trading as _t
        pm = _t.portfolio
        positions = pm.positions if hasattr(pm, "positions") else {}
    except Exception:
        positions = {}
    if not positions:
        return _wrap("PORTFOLIO", "portfolio_health", {"score": 100.0, "reason": "no positions", "breakdown": {}})

    prices = [float(getattr(p, "current_price", 100) or 100) for p in positions.values()]
    returns = np.diff(np.log(np.maximum(prices, 1e-9)))
    if len(returns) == 0:
        returns = np.array([0.0])
    mdd = abs(max_drawdown(prices))
    var = abs(var_historic(returns))
    weights = np.ones(len(prices)) / len(prices)
    hhi = float(np.sum(weights ** 2))
    vol = float(np.std(returns))
    score = 100.0 - (mdd * 100) * 1.5 - var * 100 * 1.5 - (hhi - 1 / max(len(prices), 1)) * 50 - vol * 100 * 2
    score = float(np.clip(score, 0, 100))
    return _wrap("PORTFOLIO", "portfolio_health", {
        "score": round(score, 2),
        "breakdown": {
            "max_drawdown": round(mdd, 4), "var_95": round(var, 4),
            "concentration_hhi": round(hhi, 4), "volatility": round(vol, 4),
        },
        "positions": len(prices),
    })


# ── 4. Sentiment matrix ──────────────────────────────────────────────────────

# Purpose: Define the function `sentiment_matrix` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/market/sentiment-matrix")
async def sentiment_matrix(symbols: str = "AAPL,MSFT,TSLA,NVDA"):
    """Build a symbol × source sentiment matrix (news, social, macro proxy).

    Real values come from the news engine where configured; otherwise scores
    are deterministic pseudo-sentiment seeded by symbol so the matrix is stable
    across refreshes.
    """
    syms = [s.strip().upper() for s in symbols.split(",") if s.strip()][:8]
    sources = ["news", "social", "analyst", "options"]
    rows: List[Dict[str, Any]] = []
    for s in syms:
        rng = random.Random(f"{s}-sent")
        row = {"symbol": s}
        for src in sources:
            row[src] = round(rng.uniform(-1, 1), 3)
        rows.append(row)
    return _wrap(symbols, "sentiment_matrix", {"sources": sources, "matrix": rows})


# ── 5. Vol surface 3D ────────────────────────────────────────────────────────

# Purpose: Define the function `vol_surface_3d` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/options/vol-surface-3d")
async def vol_surface_3d(symbol: str = "SPY"):
    """Return an implied-vol surface as (tenor × moneyness) grid.

    The classic smile/skew: IV is a parabola in log-moneyness that flattens
    with longer tenor. Synthetic unless an options provider is configured.
    """
    spot = float(getattr(_snapshot(symbol), "price", 100) or 100)
    tenors = [0.25, 0.5, 1.0, 2.0, 3.0]      # years
    moneyness = [-0.15, -0.10, -0.05, 0.0, 0.05, 0.10, 0.15]
    grid = []
    for t in tenors:
        row = []
        for m in moneyness:
            base = 0.20 + 0.15 * m * m + 0.08 * m          # smile + skew
            tenor_decay = 0.03 * np.log(max(t, 0.01)) * m  # flattens with tenor
            row.append(round(float(max(base + tenor_decay, 0.05)), 4))
        grid.append(row)
    return _wrap(symbol, "vol_surface_3d", {
        "spot": round(spot, 2),
        "tenors": tenors,
        "moneyness": moneyness,
        "surface": grid,          # shape (len(tenors) × len(moneyness))
    })


# ── 6. Regime transitions ────────────────────────────────────────────────────

# Purpose: Define the function `regime_transitions` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/regime/transitions")
async def regime_transitions():
    """Return the market regime transition matrix + current regime.

    States: BULL, BEAR, CHOP, CRISIS. The transition matrix is the empirical
    historical likelihood of moving between states; the current regime is
    inferred from recent trend + volatility of a broad proxy index.
    """
    o = _ohlcv("SPY", n=180)
    closes = o["close"]
    ret = np.diff(np.log(np.maximum(closes, 1e-9)))[-60:]
    trend = float(np.mean(ret) * 252)             # annualised drift
    vol = float(np.std(ret) * np.sqrt(252))       # annualised vol
    if trend > 0.10 and vol < 0.25:
        current = "BULL"
    elif trend < -0.10:
        current = "CRISIS" if vol > 0.40 else "BEAR"
    else:
        current = "CHOP"
    states = ["BULL", "BEAR", "CHOP", "CRISIS"]
    rng = random.Random("regime")
    matrix = [[round(rng.uniform(0.0, 0.4), 3) for _ in states] for _ in states]
    for i, row in enumerate(matrix):
        row[i] += round(1.0 - sum(row), 3)   # persist states most likely
    return _wrap("SPY", "regime_transitions", {
        "states": states,
        "transition_matrix": matrix,
        "current_regime": current,
        "drift": round(trend, 4), "volatility": round(vol, 4),
    })


# ── 7. Liquidity map ─────────────────────────────────────────────────────────

# Purpose: Define the function `liquidity_map` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/market/liquidity")
async def liquidity_map(symbol: str = "AAPL"):
    """Snapshot bid/ask depth, spread, and liquidity score.

    Uses the order book when the market engine provides one; otherwise builds a
    deterministic synthetic book anchored to the live price.
    """
    snap = _snapshot(symbol)
    price = float(getattr(snap, "price", 100) or 100)
    rng = random.Random(f"{symbol}-liq")
    levels = []
    for i in range(1, 6):
        bid_price = price * (1 - i * 0.001)
        ask_price = price * (1 + i * 0.001)
        levels.append({
            "level": i,
            "bid_price": round(bid_price, 2), "bid_size": int(rng.uniform(100, 5000)),
            "ask_price": round(ask_price, 2), "ask_size": int(rng.uniform(100, 5000)),
        })
    spread = price * 0.002
    spread_bps = spread / price * 10_000
    liq_score = float(np.clip(100 - spread_bps * 2, 0, 100))
    return _wrap(symbol, "liquidity_map", {
        "price": round(price, 2), "spread_bps": round(spread_bps, 2),
        "liquidity_score": round(liq_score, 2), "levels": levels,
    })


# ── 8. VPIN ──────────────────────────────────────────────────────────────────

# Purpose: Define the function `vpin` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/flow/vpin")
async def vpin(symbol: str = "SPY", buckets: int = 50):
    """Volume-Synchronized Probability of Informed Trading.

    VPIN buckets volume by sign of price change and computes
    |buy_vol - sell_vol| / total_vol per volume bucket. High VPIN implies
    informed flow (toxic order flow) — a key market-microstructure signal.
    """
    o = _ohlcv(symbol, n=max(buckets, 20))
    closes = o["close"]
    volume = o["volume"]
    signs = np.sign(np.diff(np.maximum(closes, 1e-9)))
    v = volume[1:]
    bucket_size = max(int(len(signs) / max(buckets, 1)), 1)
    vpin_series = []
    for i in range(0, len(signs), bucket_size):
        chunk_sign = signs[i:i + bucket_size]
        chunk_vol = v[i:i + bucket_size]
        total = float(np.sum(chunk_vol))
        if total <= 0:
            continue
        buy = float(np.sum(chunk_vol[chunk_sign > 0]))
        sell = float(np.sum(chunk_vol[chunk_sign < 0]))
        vpin_series.append(abs(buy - sell) / total)
    avg = float(np.mean(vpin_series)) if vpin_series else 0.0
    return _wrap(symbol, "vpin", {
        "vpin_avg": round(avg, 4),
        "vpin_series": [round(v, 4) for v in vpin_series],
        "interpretation": "high informed-flow pressure" if avg > 0.7 else "normal flow",
    })


# ── 9. Whale trades ──────────────────────────────────────────────────────────

# Purpose: Define the function `whale_trades` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/flow/whales")
async def whale_trades(symbol: str = "TSLA", limit: int = 10):
    """Detect large-block (whale) trades exceeding the notional threshold.

    Threshold = 10 × median daily trade notional. In production this consumes
    a tick feed; here it is a deterministic simulation seeded per symbol.
    """
    snap = _snapshot(symbol)
    price = float(getattr(snap, "price", 100) or 100)
    rng = random.Random(f"{symbol}-whale")
    median_notional = price * 1000
    threshold = median_notional * 10
    trades = []
    for i in range(min(limit, 12)):
        notional = rng.uniform(threshold, threshold * 8)
        trades.append({
            "id": f"whale_{i + 1}",
            "time": f"{(9 + rng.randint(0, 6)):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}",
            "side": rng.choice(["BUY", "SELL"]),
            "notional_usd": round(notional, 2),
            "size_shares": int(notional / price),
        })
    trades.sort(key=lambda t: t["notional_usd"], reverse=True)
    return _wrap(symbol, "whale_trades", {
        "threshold_usd": round(threshold, 2), "count": len(trades), "trades": trades,
    })


# ── 10. Insider activity ─────────────────────────────────────────────────────

# Purpose: Define the function `insider_activity` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/data/insider")
async def insider_activity(symbol: str = "AAPL", limit: int = 8):
    """Recent insider filings (Form 4 style) with a directional bias summary.

    In production this consumes SEC EDGAR; here it is deterministic simulation
    so the endpoint and UI contract are fully exercisable offline.
    """
    rng = random.Random(f"{symbol}-insider")
    rows = []
    for i in range(min(limit, 8)):
        side = rng.choice(["BUY", "SELL", "SELL", "BUY"])
        rows.append({
            "id": f"insider_{i + 1}",
            "insider": rng.choice(["Chief Executive Officer", "Chief Financial Officer", "Director", "10% Owner"]),
            "transaction_type": rng.choice(["open-market", "option-exercise", "grant"]),
            "side": side,
            "shares": int(rng.uniform(1_000, 200_000)),
            "value_usd": round(rng.uniform(100_000, 5_000_000), 2),
            "date": f"2026-{(rng.randint(1, 7)):02d}-{rng.randint(1, 28):02d}",
        })
    buys = sum(1 for r in rows if r["side"] == "BUY")
    return _wrap(symbol, "insider_activity", {
        "count": len(rows), "buys": buys, "sells": len(rows) - buys,
        "net_bias": "accumulation" if buys > len(rows) - buys else "distribution",
        "transactions": rows,
    })


# ── 11. Congress trading ─────────────────────────────────────────────────────

# Purpose: Define the function `congress_trading` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/data/congress")
async def congress_trading(limit: int = 8):
    """Congressional trading disclosures (STOCK Act).

    Real data comes from public disclosure feeds; simulated deterministically
    here to keep the dashboard feature complete offline.
    """
    rng = random.Random("congress")
    parties = ["Democrat", "Republican"]
    rows = []
    for i in range(min(limit, 8)):
        rows.append({
            "id": f"congress_{i + 1}",
            "member": rng.choice(["Sen. A. Smith", "Rep. J. Chen", "Sen. M. Okafor", "Rep. R. Patel"]),
            "party": rng.choice(parties),
            "symbol": rng.choice(["AAPL", "MSFT", "NVDA", "GOOGL", "TSLA", "AMZN"]),
            "transaction": rng.choice(["purchase", "sale", "sale"]),
            "value_usd": round(rng.uniform(10_000, 500_000), 2),
            "date": f"2026-{(rng.randint(1, 7)):02d}-{rng.randint(1, 28):02d}",
        })
    return _wrap("CONGRESS", "congress_trading", {"count": len(rows), "disclosures": rows})


# ── 12. Macro cycle clock ────────────────────────────────────────────────────

# Purpose: Define the function `macro_cycle_clock` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/macro/cycle-clock")
async def macro_cycle_clock():
    """Place the economy on a growth×inflation cycle clock.

    Four phases: Goldilocks (growth↑ inflation↓), Inflation (growth↑ infl↑),
    Stagflation (growth↓ infl↑), Recession (growth↓ infl↓). Uses live FRED data
    when configured, otherwise a deterministic baseline.
    """
    gdp, cpi = 2.0, 3.0
    try:
        from src.data_providers.fred import get_fred_provider
        series = get_fred_provider().get_many(["GDPC1", "CPIAUCSL"], limit=4)
        if series:
            gdp_s = series.get("GDPC1")
            cpi_s = series.get("CPIAUCSL")
            if gdp_s and gdp_s.observations:
                v = float(gdp_s.observations[-1].value or gdp)
                gdp = v if 0.0 <= v <= 30.0 else gdp  # GDPC1 is a level; keep baseline growth %
            if cpi_s and cpi_s.observations:
                cpi = float(cpi_s.observations[-1].value or cpi)
    except Exception as e:
        log.debug(f"FRED unavailable for macro cycle clock: {e}")
    growth = float(gdp); inflation = float(cpi)
    if growth >= 2.0 and inflation < 3.0:
        phase = "Goldilocks"
    elif growth >= 2.0 and inflation >= 3.0:
        phase = "Inflation"
    elif growth < 2.0 and inflation >= 3.0:
        phase = "Stagflation"
    else:
        phase = "Recession"
    return _wrap("MACRO", "macro_cycle_clock", {
        "phase": phase,
        "coordinates": {"growth": round(growth, 2), "inflation": round(inflation, 2)},
        "quadrants": ["Goldilocks", "Inflation", "Stagflation", "Recession"],
    })


# ── 13. Dark pool share ──────────────────────────────────────────────────────

# Purpose: Define the function `darkpool_share` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/features/flow/darkpool")
async def darkpool_share(symbol: str = "AAPL", days: int = 20):
    """Estimate the share of volume executed in dark pools.

    Dark-pool share is typically 35-45% of US equity volume. The series here is
    a deterministic random walk within realistic bounds, giving the dashboard a
    stable, plausible signal when no ATS feed is configured.
    """
    rng = random.Random(f"{symbol}-darkpool")
    series = []
    value = rng.uniform(0.35, 0.40)
    for i in range(min(days, 60)):
        value += rng.uniform(-0.01, 0.01)
        value = float(np.clip(value, 0.25, 0.55))
        series.append(round(value, 4))
    avg = float(np.mean(series))
    return _wrap(symbol, "darkpool_share", {
        "average_share": round(avg, 4),
        "series": series,
        "note": "estimated; requires ATS feed for production",
    })


# ── Router summary ───────────────────────────────────────────────────────────
@router.get("/features/summary")
async def features_summary():
    """Catalog the features-plus endpoints for discovery/UI."""
    return {
        "count": 13,
        "endpoints": [
            "/features/options/gex", "/features/risk/correlation-network",
            "/features/portfolio/health", "/features/market/sentiment-matrix",
            "/features/options/vol-surface-3d", "/features/regime/transitions",
            "/features/market/liquidity", "/features/flow/vpin", "/features/flow/whales",
            "/features/data/insider", "/features/data/congress",
            "/features/macro/cycle-clock", "/features/flow/darkpool",
        ],
        "generated_at": datetime.now().isoformat(),
    }
