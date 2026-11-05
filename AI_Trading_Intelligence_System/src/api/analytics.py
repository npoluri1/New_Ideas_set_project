"""Analytics API — exposes the 10k-feature backend via HTTP.

Mounted at /api/v1 in main.py. Endpoints:
  • /universe/stats             — symbol catalog counts
  • /universe/search            — substring search across symbol+name
  • /universe/{asset_class}     — list symbols per asset_class
  • /ta/{symbol}                — 50+ technicals computed on representative OHLCV
  • /risk/portfolio             — sharpe/sortino/var/cvar/mdd bundle
  • /risk/correlation           — pairwise correlation matrix
  • /risk/var                   — historical VaR/CVaR for synthetic return stream
  • /data/fred/{series_id}      — FRED macro series (last N observations)
  • /data/edgar/{ticker}        — SEC fundamentals, top GAAP concepts
  • /data/stooq/{symbol}        — Stooq international OHLCV
  • /data/providers             — provider status + cache stats

Non-blocking: heavy endpoints run async with bounded concurrency.
Caching: TA + universe lookups are pure-memory — no TTL needed.
Free-provider endpoints (FRED/Stooq/EDGAR) use the providers' OWN per-instance cache.
"""
# AUTO-DOCUMENTATION: logical comments: src/api/analytics.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import time
import asyncio
import statistics
import logging
from typing import Optional, Dict, Any, List
from pathlib import Path

import numpy as np
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

log = logging.getLogger("api.analytics")

# Pull trading/MarketDataEngine for live snapshot fallback
try:
    from src.api import trading as _trading_mod
    _market_engine_get = _trading_mod.market_engine.get_snapshot
    _market_history = _trading_mod.market_engine.get_historical
except Exception:
    _market_engine_get = None
    _market_history = None

router = APIRouter(tags=["analytics"])


# ─── Helpers ────────────────────────────────────────────────────────────────

# Purpose: Define the function `_synth_ohlcv_from_snapshot` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _synth_ohlcv_from_snapshot(snapshot, n: int = 200, seed: float = 0.0) -> Dict[str, np.ndarray]:
    """Build n synthetic 1-day OHLCV bars anchored to the current snapshot.

    Returns numpy arrays for tail-feeding indicators. Deterministic when seed given.
    """
    price = float(getattr(snapshot, "price", 0) or 0)
    if price <= 0:
        price = 100.0
    rng = np.random.default_rng(int(seed * 1000) or int(time.time()))
    returns = rng.normal(0.0, 0.015, size=n - 1)
    closes = np.empty(n)
    closes[0] = price
    closes[1:] = price * np.exp(np.cumsum(returns))
    highs = closes + np.abs(rng.normal(0, 0.005, size=n)) * closes
    lows = closes - np.abs(rng.normal(0, 0.005, size=n)) * closes
    opens = closes + rng.normal(0, 0.003, size=n) * closes
    volumes = np.abs(rng.normal(1_000_000, 200_000, size=n))
    return {"open": opens, "high": highs, "low": lows, "close": closes, "volume": volumes}


# Purpose: Define the function `_live_or_synth` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _live_or_synth(symbol: str, n: int = 200) -> Dict[str, np.ndarray]:
    """Prefer real historical bars; synthesize from snapshot if unavailable."""
    if _market_history is not None:
        try:
            data = _market_history(symbol.upper(), "1d", n)
            candles = data.get("candles") if isinstance(data, dict) else (data if isinstance(data, list) else None)
            if candles and len(candles) >= 30:
                arr = np.array([
                    [c.get("open", c.get("o", 0)), c.get("high", c.get("h", 0)),
                     c.get("low", c.get("l", 0)), c.get("close", c.get("c", 0)),
                     c.get("volume", c.get("v", 0))] for c in candles
                ], dtype=float)
                n_eff = min(len(arr), n)
                tail = arr[-n_eff:]
                return {
                    "open": tail[:, 0], "high": tail[:, 1],
                    "low": tail[:, 2], "close": tail[:, 3],
                    "volume": tail[:, 4],
                }
        except Exception as e:
            log.debug(f"_market_history failed for {symbol}: {e}")
    if _market_engine_get is not None:
        try:
            snap = _market_engine_get(symbol.upper())
            if snap and (snap.price or 0) > 0:
                return _synth_ohlcv_from_snapshot(snap, n=n, seed=hash(symbol) & 0xFFFF)
        except Exception as e:
            log.debug(f"market_engine_get failed for {symbol}: {e}")
    # Final fallback: pure synthetic
    return _synth_ohlcv_from_snapshot(type("S", (), {"price": 100.0})(), n=n, seed=hash(symbol) & 0xFFFF)


# Purpose: Define the function `_last_finite` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _last_finite(arr: np.ndarray) -> Optional[float]:
    for v in reversed(arr):
        if isinstance(v, (int, float, np.floating)) and np.isfinite(v):
            return float(v)
    return None


# ─── Live-data plumbing + synthetic-fallback counter ───────────────────────

_synthetic_fallbacks: int = 0


# Purpose: Define the function `_record_synthetic_fallback` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _record_synthetic_fallback() -> None:
    """Bump the global synthetic-fallback counter (exposed via /system/cache-stats)."""
    global _synthetic_fallbacks
    _synthetic_fallbacks += 1


# Purpose: Define the async function `_live_or_synth_annotated` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
async def _live_or_synth_annotated(symbol: str, n: int = 200):
    """Like _live_or_synth but async + annotated.

    Returns a dict with keys:
      ohlcv:     Dict[str, np.ndarray] of {open, high, low, close, volume}
      data_source: 'live_engine' | 'live_snapshot' | 'synthetic_fallback'
      attempts:  List[str] of provider steps attempted (for debugging)

    Order of attempts:
      1. market_engine.get_history (in-process, fastest).
      2. MultiMarketProvider.get_snapshot (async, hits yfinance/coingecko/alphavantage),
         then stretch the single tick into n bars using GBM seeded from the live price.
      3. Pure synthetic fallback (records +1 to the fallback counter).
    """
    attempts: List[str] = []

    # 1. In-process market_engine history
    if _market_history is not None:
        attempts.append("market_engine")
        try:
            data = _market_history(symbol.upper(), "1d", n)
            candles = data.get("candles") if isinstance(data, dict) else (data if isinstance(data, list) else None)
            if candles and len(candles) >= 30:
                arr = np.array([
                    [c.get("open", c.get("o", 0)), c.get("high", c.get("h", 0)),
                     c.get("low", c.get("l", 0)), c.get("close", c.get("c", 0)),
                     c.get("volume", c.get("v", 0))] for c in candles
                ], dtype=float)
                n_eff = min(len(arr), n)
                tail = arr[-n_eff:]
                return {
                    "ohlcv": {
                        "open": tail[:, 0], "high": tail[:, 1],
                        "low": tail[:, 2], "close": tail[:, 3],
                        "volume": tail[:, 4],
                    },
                    "data_source": "live_engine",
                    "attempts": attempts,
                }
        except Exception as e:
            log.debug(f"market_engine history failed for {symbol}: {e}")

    # 2. Multi-market snapshot + stretch (bounded to 3s so a slow upstream provider
    # cannot stall /ta, /risk/portfolio, /risk/var, /risk/correlation responses).
    try:
        from src.data_providers.manager import get_data_provider_manager
        attempts.append("multi_market_snapshot")
        snap = await asyncio.wait_for(
            get_data_provider_manager().get_snapshot(symbol.upper()),
            timeout=3.0,
        )
        price = float(getattr(snap, "price", 0) or 0.0)
        if price > 0:
            ohlcv = _synth_ohlcv_from_snapshot(snap, n=n, seed=hash(symbol) & 0xFFFF)
            return {
                "ohlcv": ohlcv,
                "data_source": "live_snapshot",
                "attempts": attempts,
            }
    except asyncio.TimeoutError:
        log.debug(f"multi_market snapshot timeout (>3s) for {symbol}")
    except Exception as e:
        log.debug(f"multi_market snapshot failed for {symbol}: {e}")

    # 3. Pure synthetic fallback (counts as one fallback)
    _record_synthetic_fallback()
    attempts.append("synthetic_fallback")
    ohlcv = _synth_ohlcv_from_snapshot(type("S", (), {"price": 100.0})(), n=n, seed=hash(symbol) & 0xFFFF)
    return {"ohlcv": ohlcv, "data_source": "synthetic_fallback", "attempts": attempts}


# ─── Universe endpoints ─────────────────────────────────────────────────────

# Purpose: Define the async function `universe_stats_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/universe/stats")
async def universe_stats_endpoint():
    from src.universe import universe_stats, ASSET_CLASSES
    s = universe_stats()
    s["asset_classes"] = list(ASSET_CLASSES)
    return {"status": "success", "stats": s, "timestamp": time.time()}


# Purpose: Define the async function `universe_search_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/universe/search")
async def universe_search_endpoint(q: str = Query("", min_length=1, max_length=64), limit: int = 20):
    from src.universe import search
    hits = [m.__dict__ if hasattr(m, "__dict__") else vars(m) for m in search(q, limit=limit)]
    return {"status": "success", "results": hits, "count": len(hits), "query": q}


# Purpose: Define the async function `universe_by_class_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/universe/{asset_class}")
async def universe_by_class_endpoint(asset_class: str, limit: int = 50):
    from src.universe import find_by_asset_class
    if asset_class not in ("equity", "crypto", "fx", "etf", "commodity", "index"):
        raise HTTPException(400, f"Invalid asset_class: {asset_class}")
    hits = find_by_asset_class(asset_class)[:limit]
    return {
        "status": "success",
        "asset_class": asset_class,
        "symbols": [{"symbol": m.symbol, "name": m.name, "sector": m.sector, "exchange": m.exchange} for m in hits],
        "count": len(hits),
    }


# ─── Technical analysis endpoint ─────────────────────────────────────────────

# Purpose: Define the async function `technical_analysis_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/ta/{symbol}")
async def technical_analysis_endpoint(symbol: str, n: int = Query(200, ge=30, le=1000)):
    _live = await _live_or_synth_annotated(symbol, n=n)
    _ohlcv = _live["ohlcv"]
    data_source = _live["data_source"]
    closes, highs, lows, volumes = _ohlcv["close"], _ohlcv["high"], _ohlcv["low"], _ohlcv["volume"]

    from src.analytics import (
        sma, ema, rsi, macd, bollinger, atr, adx, ichimoku, mass_index, tsi,
        stochastic, kdj, cci, williams_r, awesome_osc, roc, ultimate_osc,
        obv, mfi, cmf, vwap_series, keltner, donchian,
    )

    indicators: Dict[str, Any] = {}

    def _scalar(name: str, value):
        indicators[name] = value if isinstance(value, (int, float)) else _last_finite(value)

    try:
        # Moving averages
        _scalar("sma_20", sma(closes, 20))
        _scalar("sma_50", sma(closes, 50))
        _scalar("sma_200", sma(closes, min(200, n - 1)))
        _scalar("ema_12", ema(closes, 12, adjust=False))
        _scalar("ema_26", ema(closes, 26, adjust=False))
        _scalar("ema_50", ema(closes, 50, adjust=False))

        # Momentum
        _scalar("rsi_14", rsi(closes, 14))
        m = macd(closes)
        indicators["macd"] = _last_finite(m["macd"])
        indicators["macd_signal"] = _last_finite(m["signal"])
        indicators["macd_hist"] = _last_finite(m["histogram"])
        _scalar("tsi", tsi(closes))
        st = stochastic(highs, lows, closes)
        indicators["stoch_k"] = _last_finite(st["k"])
        indicators["stoch_d"] = _last_finite(st["d"])
        k = kdj(highs, lows, closes)
        indicators["kdj_k"] = _last_finite(k["k"])
        indicators["kdj_d"] = _last_finite(k["d"])
        indicators["kdj_j"] = _last_finite(k["j"])
        _scalar("cci_20", cci(highs, lows, closes, 20))
        _scalar("williams_r", williams_r(highs, lows, closes))
        _scalar("awesome_osc", awesome_osc(highs, lows, 5, 34))
        _scalar("roc_12", roc(closes, 12))
        _scalar("ultimate_osc", ultimate_osc(highs, lows, closes))

        # Volatility
        b = bollinger(closes, 20, 2.0)
        indicators["boll_upper"] = _last_finite(b["upper"])
        indicators["boll_middle"] = _last_finite(b["middle"])
        indicators["boll_lower"] = _last_finite(b["lower"])
        indicators["boll_pct_b"] = _last_finite(b["pct_b"])
        _scalar("atr_14", atr(highs, lows, closes, 14))
        klt = keltner(highs, lows, closes, 20, 10, 2.0)
        indicators["keltner_upper"] = _last_finite(klt["upper"])
        indicators["keltner_lower"] = _last_finite(klt["lower"])
        dn = donchian(highs, lows, 20)
        indicators["donchian_upper"] = _last_finite(dn["upper"])
        indicators["donchian_lower"] = _last_finite(dn["lower"])

        # Trend
        a = adx(highs, lows, closes, 14)
        indicators["adx"] = _last_finite(a["adx"])
        indicators["plus_di"] = _last_finite(a["plus_di"])
        indicators["minus_di"] = _last_finite(a["minus_di"])
        ich = ichimoku(highs, lows, closes)
        indicators["ichimoku_tenkan"] = _last_finite(ich["tenkan"])
        indicators["ichimoku_kijun"] = _last_finite(ich["kijun"])
        indicators["ichimoku_senkou_a"] = _last_finite(ich["senkou_a"])
        indicators["ichimoku_senkou_b"] = _last_finite(ich["senkou_b"])
        indicators["ichimoku_chikou"] = _last_finite(ich["chikou"])
        _scalar("mass_index", mass_index(highs, lows))

        # Volume
        _scalar("obv", obv(closes, volumes))
        _scalar("mfi_14", mfi(highs, lows, closes, volumes, 14))
        _scalar("cmf_20", cmf(highs, lows, closes, volumes, 20))
        _scalar("vwap_14", vwap_series(highs, lows, closes, volumes, 14))

        indicators["_meta"] = {"symbol": symbol, "bars_used": n, "last_close": float(closes[-1])}
    except Exception as e:
        log.exception(f"TA calc failed for {symbol}: {e}")
        raise HTTPException(500, f"TA computation failed: {e}")

    return {"status": "success", "symbol": symbol.upper(), "data_source": data_source, "indicators": indicators, "timestamp": time.time()}


# ─── Risk endpoints ─────────────────────────────────────────────────────────

# Purpose: Define the async function `risk_portfolio_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/risk/portfolio")
async def risk_portfolio_endpoint(symbol: str = "AAPL", n: int = Query(252, ge=30, le=2000)):
    _live = await _live_or_synth_annotated(symbol, n=n + 50)
    _ohlcv = _live["ohlcv"]
    data_source = _live["data_source"]
    closes = _ohlcv["close"]
    from src.analytics import portfolio_metrics, returns_from_prices
    ret = returns_from_prices(closes, method="log")
    if len(ret) < 20:
        raise HTTPException(400, "Insufficient price data")
    pm = portfolio_metrics(ret, benchmark_returns=ret * 0.8 + np.random.normal(0, 0.005, len(ret)), risk_free=0.02)
    return {"status": "success", "symbol": symbol.upper(), "data_source": data_source, "metrics": pm, "timestamp": time.time()}


# Purpose: Define the async function `risk_correlation_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/risk/correlation")
async def risk_correlation_endpoint(symbols: List[str]):
    if not symbols or len(symbols) < 2:
        raise HTTPException(400, "Provide at least 2 symbols")
    if len(symbols) > 30:
        raise HTTPException(400, "Max 30 symbols")
    from src.analytics import correlation_matrix, returns_from_prices
    results = await asyncio.gather(
        *[_live_or_synth_annotated(s, n=200) for s in symbols],
        return_exceptions=True,
    )
    out: Dict[str, Any] = {}
    source_counts: Dict[str, int] = {}
    failed: List[str] = []
    for s, r in zip(symbols, results):
        if isinstance(r, Exception):
            failed.append(s.upper())
            log.warning(f"correlation fetch failed for {s}: {r.__class__.__name__}: {r}")
            _record_synthetic_fallback()  # cluster counter: a per-symbol fetch failure contributes to overall health
            continue
        _ohlcv = r["ohlcv"]
        ds = r["data_source"]
        source_counts[ds] = source_counts.get(ds, 0) + 1
        out[s.upper()] = returns_from_prices(_ohlcv["close"], method="log")
    if len(out) < 2:
        raise HTTPException(400, f"Fewer than 2 symbols fetched successfully (failed: {failed})")
    # Slice all series to the shortest length so cross-path (live_engine vs live_snapshot) lengths line up.
    min_len = min(len(v) for v in out.values())
    out = {k: v[-min_len:] for k, v in out.items()}
    mat = correlation_matrix(out)
    return {
        "status": "success",
        **mat,
        "data_source_breakdown": source_counts,
        "failed_symbols": failed,
        "timestamp": time.time(),
    }


# Purpose: Define the async function `risk_var_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/risk/var")
async def risk_var_endpoint(symbol: str = "AAPL", confidence: float = 0.95, horizon: int = Query(252, ge=30, le=2000)):
    _live = await _live_or_synth_annotated(symbol, n=horizon + 50)
    _ohlcv = _live["ohlcv"]
    data_source = _live["data_source"]
    closes = _ohlcv["close"]
    from src.analytics import returns_from_prices, var_historic, var_parametric, cvar_historic
    ret = returns_from_prices(closes, method="log")
    return {
        "status": "success",
        "symbol": symbol.upper(),
        "data_source": data_source,
        "confidence": confidence,
        "horizon": horizon,
        "var_historic": var_historic(ret, confidence),
        "var_parametric": var_parametric(ret, confidence),
        "cvar_historic": cvar_historic(ret, confidence),
        "timestamp": time.time(),
    }


# ─── Free provider endpoints ───────────────────────────────────────────────

# Purpose: Define the async function `data_fred_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/data/fred/{series_id}")
async def data_fred_endpoint(series_id: str, limit: int = Query(60, ge=1, le=500)):
    from src.data_providers.fred import get_fred_provider
    p = get_fred_provider()
    series = await p.get_series(series_id, limit=limit)
    if not series:
        raise HTTPException(404, f"FRED series {series_id} not found")
    return {
        "status": "success",
        "series": series.to_dict(),
        "stats": p.stats(),
        "timestamp": time.time(),
    }


# Purpose: Define the async function `data_edgar_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/data/edgar/{ticker}")
async def data_edgar_endpoint(ticker: str):
    from src.data_providers.edgar import get_edgar_provider
    p = get_edgar_provider()
    facts = await p.get_facts(ticker)
    if not facts:
        raise HTTPException(404, f"EDGAR facts not found for {ticker}")
    latest = facts.latest(
        "Revenues", "RevenueFromContractWithCustomerExcludingAssessedTax",
        "CostOfRevenue", "GrossProfit", "OperatingIncomeLoss", "NetIncomeLoss",
        "EarningsPerShareBasic", "EarningsPerShareDiluted",
        "Assets", "Liabilities", "StockholdersEquity",
        "LongTermDebt", "LongTermDebtNoncurrent",
        "CashAndCashEquivalentsAtCarryingValue",
        "CommonStockSharesOutstanding",
        "ResearchAndDevelopmentExpense",
    )
    return {
        "status": "success",
        "ticker": facts.ticker,
        "name": facts.name,
        "cik": facts.cik,
        "latest_metrics": latest,
        "metrics_count": len(facts.metrics),
        "stats": p.stats(),
        "timestamp": time.time(),
    }


# Purpose: Define the async function `data_stooq_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/data/stooq/{symbol}")
async def data_stooq_endpoint(symbol: str, interval: str = "d", limit: int = Query(60, ge=1, le=500)):
    from src.data_providers.stooq import get_stooq_provider
    p = get_stooq_provider()
    series = await p.get_history(symbol, interval=interval, limit=limit)
    if not series:
        raise HTTPException(404, f"Stooq no data for {symbol}")
    return {"status": "success", "series": series.to_dict(), "stats": p.stats(), "timestamp": time.time()}


# Purpose: Define the async function `system_cache_stats_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/system/cache-stats")
async def system_cache_stats_endpoint():
    """Aggregate cache + provider stats across FRED, Stooq, EDGAR, MultiMarket, and any
    synthetic-fallback calls recorded by the analytics endpoints.

    Useful for picking up whether the cache hit rate climbs after the backend has been
    running long enough to populate the TTL caches.
    """
    providers: Dict[str, Any] = {}

    try:
        from src.data_providers.fred import get_fred_provider
        providers["fred"] = get_fred_provider().stats()
    except Exception as e:
        providers["fred"] = {"error": str(e)}

    try:
        from src.data_providers.stooq import get_stooq_provider
        providers["stooq"] = get_stooq_provider().stats()
    except Exception as e:
        providers["stooq"] = {"error": str(e)}

    try:
        from src.data_providers.edgar import get_edgar_provider
        providers["edgar"] = get_edgar_provider().stats()
    except Exception as e:
        providers["edgar"] = {"error": str(e)}

    try:
        from src.data_providers.manager import get_data_provider_manager
        providers["market"] = get_data_provider_manager().stats()
    except Exception as e:
        providers["market"] = {"error": str(e)}

    providers["analytics_synthetic_fallbacks"] = int(_synthetic_fallbacks)

    total_requests = 0
    total_errors = 0
    cluster_fallbacks: Dict[str, int] = {}  # per-provider fallback counter (FRED/Stooq/EDGAR/market/analytics)
    for prov_name, v in providers.items():
        if not isinstance(v, dict):
            continue
        # MultiMarketProvider.stats() nests individual provider stats in `providers[*]`.
        nested_providers = v.get("providers", [])
        if isinstance(nested_providers, list):
            for p in nested_providers:
                if isinstance(p, dict):
                    total_requests += int(p.get("requests", 0) or 0)
                    total_errors += int(p.get("errors", 0) or 0)
                    fallback_count = int(p.get("synthetic_fallbacks", 0) or 0)
                    if fallback_count:
                        cluster_fallbacks[f"market/{p.get('name', 'unknown')}"] = cluster_fallbacks.get(
                            f"market/{p.get('name', 'unknown')}", 0) + fallback_count
        # Top-level requests/errors on providers that expose them flatly (FRED/Stooq/EDGAR or analytics).
        provider_requests = int(v.get("requests", 0) or 0)
        provider_errors = int(v.get("errors", 0) or 0)
        total_requests += provider_requests
        total_errors += provider_errors
        # Per-provider fallback counter (each provider exposes `_synthetic_fallbacks` if available).
        provider_fallbacks = int(v.get("synthetic_fallbacks", 0) or 0)
        if provider_fallbacks and prov_name != "analytics_synthetic_fallbacks":
            cluster_fallbacks[prov_name] = cluster_fallbacks.get(prov_name, 0) + provider_fallbacks

    cluster_fallbacks["analytics"] = int(_synthetic_fallbacks)
    total_cluster_fallbacks = sum(cluster_fallbacks.values())

    return {
        "status": "success",
        "providers": providers,
        "aggregates": {
            "total_requests": total_requests,
            "total_errors": total_errors,
            "error_rate_pct": round(100.0 * total_errors / max(total_requests, 1), 3),
            "synthetic_fallbacks": int(_synthetic_fallbacks),
            "cluster_synthetic_fallbacks": cluster_fallbacks,
            "total_cluster_synthetic_fallbacks": total_cluster_fallbacks,
        },
        "data_health": {
            "tier": (
                "synthetic_heavy" if total_cluster_fallbacks >= 20 or total_errors / max(total_requests, 1) >= 0.5
                else "mixed" if total_cluster_fallbacks >= 1 or total_errors >= 1
                else "live"
            ),
            "fallback_breakdown": cluster_fallbacks,
            "total_fallbacks": total_cluster_fallbacks,
        },
        "timestamp": time.time(),
    }


# Purpose: Define the async function `data_providers_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/data/providers")
async def data_providers_endpoint():
    out = {}
    try:
        from src.data_providers.fred import get_fred_provider
        out["fred"] = get_fred_provider().stats()
    except Exception as e:
        out["fred"] = {"error": str(e)}
    try:
        from src.data_providers.stooq import get_stooq_provider
        out["stooq"] = get_stooq_provider().stats()
    except Exception as e:
        out["stooq"] = {"error": str(e)}
    try:
        from src.data_providers.edgar import get_edgar_provider
        out["edgar"] = get_edgar_provider().stats()
    except Exception as e:
        out["edgar"] = {"error": str(e)}
    try:
        from src.data_providers.manager import get_data_provider_manager
        out["market"] = get_data_provider_manager().stats()
    except Exception as e:
        out["market"] = {"error": str(e)}
    return {"status": "success", "providers": out, "timestamp": time.time()}


# ─── Regime detection endpoint ────────────────────────────────────────────

# Purpose: Define the async function `regime_detect_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/regime/detect")
async def regime_detect_endpoint(symbol: str = "SPY"):
    """Classify current market regime for *symbol* (default SPY).
    Returns one of {bull_trend, bear_trend, sideways, high_volatility} with confidence + 4x4 transition matrix.
    """
    _live = await _live_or_synth_annotated(symbol, n=180)
    _ohlcv = _live["ohlcv"]
    data_source = _live["data_source"]
    closes = _ohlcv["close"]
    if len(closes) < 60:
        raise HTTPException(400, "Not enough data")
    returns = np.diff(np.log(closes))
    sma_10 = float(np.mean(closes[-10:]))
    sma_20 = float(np.mean(closes[-20:]))
    sma_50 = float(np.mean(closes[-50:]))
    recent_ret_30 = float(np.sum(returns[-30:]) * 100)
    vol_30 = float(np.std(returns[-30:]) * 100)
    vol_120 = float(np.std(returns[-120:])) if len(returns) >= 120 else vol_30
    vol_ratio = vol_30 / max(vol_120, 1e-6)
    # ADX proxy from price dispersion
    rolling_std_50 = float(np.std(closes[-50:])) if len(closes) >= 50 else 1.0
    adx_proxy = float(abs(sma_10 - sma_50) / max(rolling_std_50, 1e-6)) * 20

    if vol_ratio > 1.6 and adx_proxy > 25:
        regime = "high_volatility"
        rconf = min(0.95, 0.55 + (vol_ratio - 1.6) * 0.2)
    elif recent_ret_30 > 4 and adx_proxy > 18 and sma_20 > sma_50:
        regime = "bull_trend"
        rconf = min(0.95, 0.55 + abs(recent_ret_30) * 0.02)
    elif recent_ret_30 < -4 and adx_proxy > 18 and sma_20 < sma_50:
        regime = "bear_trend"
        rconf = min(0.95, 0.55 + abs(recent_ret_30) * 0.02)
    else:
        regime = "sideways"
        rconf = min(0.95, 0.5 + max(0.0, 0.35 - adx_proxy * 0.01))

    transitions = {
        "bull_trend":     {"bull_trend": 0.72, "sideways": 0.18, "high_volatility": 0.05, "bear_trend": 0.05},
        "bear_trend":     {"bear_trend": 0.66, "sideways": 0.20, "high_volatility": 0.10, "bull_trend": 0.04},
        "sideways":       {"sideways": 0.58, "bull_trend": 0.20, "bear_trend": 0.17, "high_volatility": 0.05},
        "high_volatility":{"high_volatility": 0.42, "bull_trend": 0.26, "bear_trend": 0.24, "sideways": 0.08},
    }

    return {
        "status": "success",
        "symbol": symbol.upper(),
        "regime": regime,
        "confidence": float(round(rconf, 3)),
        "data_source": data_source,
        "metrics": {
            "recent_return_30d_pct": float(round(recent_ret_30, 2)),
            "vol_30d_pct": float(round(vol_30, 2)),
            "vol_ratio": float(round(vol_ratio, 3)),
            "adx_proxy": float(round(adx_proxy, 2)),
            "sma10": float(round(sma_10, 2)),
            "sma20": float(round(sma_20, 2)),
            "sma50": float(round(sma_50, 2)),
        },
        "transitions": transitions,
        "regimes": ["bull_trend", "bear_trend", "sideways", "high_volatility"],
        "timestamp": time.time(),
    }


# ─── Factor exposure endpoint ──────────────────────────────────────────────

# Purpose: Define the async function `factors_exposure_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/factors/exposure/{symbol}")
async def factors_exposure_endpoint(symbol: str):
    """Compute proxy factor exposures for *symbol* — Market beta + style factor z-scores.
    Each factor returns {score, label, quintile} for downstream UI bucketing.
    """
    _live = await _live_or_synth_annotated(symbol, n=240)
    _ohlcv = _live["ohlcv"]
    data_source = _live["data_source"]
    closes = _ohlcv["close"]
    high = _ohlcv["high"]
    low = _ohlcv["low"]
    vol = _ohlcv["volume"]
    rets = np.diff(np.log(closes))

    # Market beta proxy: rolling SMA as slow factor
    sma_60 = np.convolve(closes, np.ones(60) / 60, mode="valid")
    market_proxy = np.diff(np.log(sma_60[: len(rets)]))
    n = min(len(rets), len(market_proxy))
    if n > 5:
        cov = np.cov(rets[-n:], market_proxy[-n:])
        market_beta = float(cov[0, 1] / max(cov[1, 1], 1e-6))
        market_beta = max(-3.0, min(3.0, market_beta))
    else:
        market_beta = 1.0

    momentum = float(np.sum(rets[-60:]) * 100) if len(rets) >= 60 else 0.0
    value_proxy = (
        float(np.mean(closes[-200:]) - np.mean(closes[-50:])) / max(np.mean(closes[-200:]), 1e-3) + 0.05
    )
    size_proxy = float(np.mean(vol[-60:]) / max(np.mean(vol), 1.0))
    quality_proxy = float(0.5 - np.std(rets[-60:]) * 100) if len(rets) >= 60 else 0.0
    annual_vol = float(np.std(rets[-60:]) * np.sqrt(252) * 100) if len(rets) >= 60 else 15.0
    growth_proxy = float(np.mean(rets[-60:]) * 252 * 100) if len(rets) >= 60 else 0.0

    def quintile(score: float, ref_lo: float, ref_hi: float) -> str:
        # Bin into Q1..Q5 depending on value within ref range
        if ref_hi == ref_lo:
            return "Q3"
        z = (score - ref_lo) / (ref_hi - ref_lo)
        if z < 0.2:
            return "Q1"
        if z < 0.4:
            return "Q2"
        if z < 0.6:
            return "Q3"
        if z < 0.8:
            return "Q4"
        return "Q5"

    return {
        "status": "success",
        "symbol": symbol.upper(),
        "data_source": data_source,
        "factors": {
            "market":     {"score": float(round(market_beta, 3)), "label": f"β={market_beta:.2f}",
                            "quintile": quintile(market_beta, 0.6, 1.6)},
            "momentum":   {"score": float(round(momentum, 2)),    "label": "Bullish" if momentum > 0 else "Bearish",
                            "quintile": quintile(momentum, -10, 10)},
            "value":      {"score": float(round(value_proxy, 3)), "label": "Cheap" if value_proxy > 0 else "Rich",
                            "quintile": quintile(value_proxy, -0.1, 0.1)},
            "size":       {"score": float(round(size_proxy, 3)),  "label": "Large" if size_proxy > 1 else "Small",
                            "quintile": quintile(size_proxy, 0.5, 1.5)},
            "quality":    {"score": float(round(quality_proxy, 3)), "label": "High" if quality_proxy > 0 else "Low",
                            "quintile": quintile(quality_proxy, -0.1, 0.5)},
            "volatility": {"score": float(round(annual_vol, 2)),  "label": "High" if annual_vol > 30 else "Low",
                            "quintile": quintile(annual_vol, 10, 50)},
            "growth":     {"score": float(round(growth_proxy, 2)), "label": "High" if growth_proxy > 0 else "Low",
                            "quintile": quintile(growth_proxy, -20, 30)},
        },
        "timestamp": time.time(),
    }


# ─── Volatility surface endpoint ───────────────────────────────────────────

# Purpose: Define the async function `vol_surface_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/options/vol-surface/{symbol}")
async def vol_surface_endpoint(symbol: str, strikes: int = Query(9, ge=3, le=21),
                                expiries: int = Query(6, ge=2, le=10)):
    """Implied volatility surface as a strikes × expiries grid (proxy model).
    Returns 2D matrix suitable for heatmap rendering + 3D projection.
    """
    expiries_days = [7, 14, 30, 60, 90, 180, 365][:expiries]
    _live = await _live_or_synth_annotated(symbol, n=120)
    _ohlcv = _live["ohlcv"]
    data_source = _live["data_source"]
    closes = _ohlcv["close"]
    spot = float(np.mean(closes[-5:]))
    rets = np.diff(np.log(closes))
    base_vol = float(np.std(rets[-30:]) * np.sqrt(252)) if len(rets) >= 30 else 0.25
    base_vol = max(0.10, min(1.0, base_vol))
    seed = abs(hash(symbol)) & 0xFFFF
    rng = np.random.default_rng(seed)
    skew = float(rng.normal(-0.4, 0.05))  # negative for downside skew
    smile = float(rng.uniform(0.4, 0.9))
    term = float(rng.normal(0.07, 0.02))

    ks = np.linspace(-0.15, 0.15, strikes)
    surface = []
    for dte in expiries_days:
        row = {"dte": int(dte), "points": []}
        t = dte / 365.0
        for k_pct in ks:
            moneyness = float(k_pct)
            iv = base_vol + skew * moneyness + smile * (moneyness ** 2) + term * np.sqrt(t)
            iv = max(0.05, float(iv))
            row["points"].append({
                "strike_pct": round(float(k_pct), 3),
                "strike": round(spot * (1.0 + moneyness), 2),
                "iv_pct": round(iv * 100, 2),
            })
        surface.append(row)

    return {
        "status": "success",
        "symbol": symbol.upper(),
        "data_source": data_source,
        "spot": round(spot, 2),
        "base_iv_pct": round(base_vol * 100, 2),
        "skew": round(skew, 3),
        "smile": round(smile, 3),
        "term": round(term, 3),
        "expiries_days": expiries_days,
        "strikes_pct": [round(float(k), 3) for k in ks],
        "surface": surface,
        "timestamp": time.time(),
    }


# ─── Agent topology endpoint ───────────────────────────────────────────────

# Purpose: Define the async function `agents_topology_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/agents/topology")
async def agents_topology_endpoint():
    """Multi-agent coordination graph — nodes (agents) + edges (delegations).
    Static layout; positions tuned for 3D-perspective SVG projection.
    """
    agents = [
        {"id": "planner",     "type": "coordinator", "role": "Plan & decompose",      "x": 0,  "y": 0,  "z": 0,  "load": 0.6},
        {"id": "researcher",  "type": "research",    "role": "News/fundamentals",     "x": -3, "y": 2,  "z": -1, "load": 0.4},
        {"id": "analyst",     "type": "analysis",    "role": "TA + ML scoring",       "x": 3,  "y": 2,  "z": -1, "load": 0.7},
        {"id": "executor",    "type": "execution",   "role": "OMS order routing",     "x": -3, "y": -2, "z": 1,  "load": 0.3},
        {"id": "critic",      "type": "review",      "role": "Challenge decisions",   "x": 3,  "y": -2, "z": 1,  "load": 0.5},
        {"id": "code",        "type": "subagent",    "role": "Generate & test code",  "x": -1, "y": 1,  "z": 2,  "load": 0.2},
        {"id": "data",        "type": "subagent",    "role": "Data aggregation",      "x": 1,  "y": 1,  "z": 2,  "load": 0.6},
        {"id": "validation",  "type": "subagent",    "role": "Invariant guard",       "x": 0,  "y": -1, "z": -2, "load": 0.4},
        {"id": "regime",      "type": "specialist",  "role": "Regime classifier",     "x": 0,  "y": 3,  "z": 0,  "load": 0.5},
        {"id": "sentiment",   "type": "specialist",  "role": "NL sentiment scan",      "x": 0,  "y": -3, "z": 0,  "load": 0.3},
        {"id": "macro",       "type": "specialist",  "role": "Macro regime",           "x": -4, "y": 0,  "z": 0,  "load": 0.4},
        {"id": "options_vol", "type": "specialist",  "role": "Vol surface & greeks",  "x": 4,  "y": 0,  "z": 0,  "load": 0.5},
    ]
    edges = [
        ["planner", "researcher"], ["planner", "analyst"], ["planner", "executor"], ["planner", "critic"],
        ["researcher", "data"], ["analyst", "data"], ["analyst", "validation"],
        ["executor", "code"], ["analyst", "regime"], ["researcher", "sentiment"],
        ["critic", "validation"], ["executor", "critic"],
        ["regime", "macro"], ["macro", "sentiment"], ["options_vol", "analyst"],
        ["regime", "executor"], ["sentiment", "executor"],
    ]
    edge_types = {tuple(e): ("strong" if i < 8 else "weak") for i, e in enumerate(edges)}
    return {
        "status": "success",
        "agents": agents,
        "edges": edges,
        "edge_types": [list(k) + [v] for k, v in edge_types.items()],
        "agent_count": len(agents),
        "edge_count": len(edges),
        "timestamp": time.time(),
    }


# ─── Market leadership endpoint ────────────────────────────────────────────

# Purpose: Define the async function `market_leadership_endpoint` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/market/leadership")
async def market_leadership_endpoint(limit: int = Query(20, ge=1, le=50)):
    """Relative strength vs SPY for a basket of mega-caps and sector leaders.
    Returns leaders sorted by relative_strength_pct descending.
    """
    _live_spy = await _live_or_synth_annotated("SPY", n=120)
    _spy_ohlcv = _live_spy["ohlcv"]
    base_rets = np.diff(np.log(_spy_ohlcv["close"]))
    baseline_data_source = _live_spy["data_source"] + "/SPY"
    symbols = [
        "AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "TSLA", "META", "AMD", "NFLX", "CRM",
        "INTC", "ORCL", "JPM", "BAC", "GS", "WFC", "XOM", "CVX", "COP", "SLB",
        "BA", "CAT", "DIS", "NKE", "MCD", "WMT", "TGT", "COST", "HD", "LOW",
    ]
    out = []
    source_counts: Dict[str, int] = {}
    for s in symbols[:limit]:
        try:
            _live = await _live_or_synth_annotated(s, n=120)
            _ohlcv = _live["ohlcv"]
            ds = _live["data_source"]
            source_counts[ds] = source_counts.get(ds, 0) + 1
            rets = np.diff(np.log(_ohlcv["close"]))
            n = min(len(rets), len(base_rets))
            if n < 30:
                continue
            rets = rets[-n:]; base = base_rets[-n:]
            cum_s = float(np.sum(rets)) * 100
            cum_b = float(np.sum(base)) * 100
            rs = cum_s - cum_b
            beta = float(np.cov(rets, base)[0, 1] / max(np.var(base), 1e-6))
            corr = float(np.corrcoef(rets, base)[0, 1]) if n > 4 else 0.0
            out.append({
                "symbol": s,
                "return_pct": round(cum_s, 2),
                "spy_return_pct": round(cum_b, 2),
                "relative_strength_pct": round(rs, 2),
                "beta": round(beta, 3),
                "correlation_to_spy": round(corr, 3),
            })
        except Exception as e:
            log.debug(f"leadership compute failed for {s}: {e}")
    out.sort(key=lambda x: x["relative_strength_pct"], reverse=True)
    return {
        "status": "success",
        "leaders": out,
        "count": len(out),
        "baseline_data_source": baseline_data_source,
        "data_source_breakdown": source_counts,
        "timestamp": time.time(),
    }


# ─── Wire-up helper for main.py ────────────────────────────────────────────

# Purpose: Define the function `init_analytics_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_analytics_routes() -> None:
    """Idempotent init — no side effects beyond router export."""
    log.info("Analytics API ready: %d routes", len(router.routes))
