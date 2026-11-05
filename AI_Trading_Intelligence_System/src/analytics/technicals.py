"""Vectorized technical indicators — pure numpy, no external deps.

Each function accepts 1-D numpy arrays and returns either same-length arrays
(first `period-1` rows NaN) or trimmed/last-value scalars. Functions never
silently swallow empty input — they return NaN/0.

Conventions:
- NaN returned for warm-up period.
- Lengths/periods are inclusive; ``sma(arr, 20)`` first valid value at idx=19.
- All functions are deterministic & stateless (no internal cache — let caller
  layer caching).
"""
# AUTO-DOCUMENTATION: logical comments: src/analytics/technicals.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations
import numpy as np
from typing import Tuple, Dict, Any, Optional

Array = np.ndarray
EPS = 1e-12


# Purpose: Define the function `_arr` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _arr(x) -> Array:
    a = np.asarray(x, dtype=float)
    if a.ndim != 1:
        a = a.flatten()
    return a


# Purpose: Define the function `_safe` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _safe(a: Array) -> Array:
    """Replace inf with NaN — prevents downstream NaN-poisoning."""
    return np.where(np.isfinite(a), a, np.nan)


# ─── Moving averages ────────────────────────────────────────────────────────

# Purpose: Define the function `sma` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def sma(x, period: int) -> Array:
    a = _arr(x); n = len(a)
    if period <= 0 or n == 0:
        return np.full(n, np.nan)
    out = np.full(n, np.nan)
    if period == 1:
        out[:] = a
        return out
    csum = np.cumsum(np.insert(a, 0, 0.0))
    out[period - 1:] = (csum[period:] - csum[:-period]) / period
    return _safe(out)


# Purpose: Define the function `ema` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def ema(x, period: int, adjust: bool = True) -> Array:
    a = _arr(x); n = len(a)
    if period <= 0 or n == 0:
        return np.full(n, np.nan)
    out = np.full(n, np.nan)
    alpha = 2.0 / (period + 1.0)
    if adjust:
        # Wilder-adjusted EMA — standard for trading
        prev = a[0]
        out[0] = prev
        for i in range(1, n):
            prev = a[i] * alpha + prev * (1 - alpha)
            out[i] = prev if i >= period - 1 else np.nan
        # Fill warm-up with seed
        if period > 1:
            out[: period - 1] = np.nan
    else:
        out = np.full(n, np.nan)
        prev = a[0]
        out[0] = prev
        for i in range(1, n):
            prev = a[i] * alpha + prev * (1 - alpha)
            out[i] = prev if i >= period - 1 else np.nan
    return _safe(out)


# Purpose: Define the function `wma` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def wma(x, period: int) -> Array:
    a = _arr(x); n = len(a)
    if period <= 0 or n < period:
        return np.full(n, np.nan)
    weights = np.arange(1, period + 1, dtype=float)
    out = np.full(n, np.nan)
    for i in range(period - 1, n):
        window = a[i - period + 1: i + 1]
        out[i] = np.dot(window, weights) / weights.sum()
    return _safe(out)


# Purpose: Define the function `hma` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def hma(x, period: int) -> Array:
    # Hull MA = WMA(WMA(n/2) * 2 − WMA(n), sqrt(n))
    half = max(int(period / 2), 1)
    sqrt_p = max(int(np.sqrt(period)), 1)
    return wma(2 * wma(x, half) - wma(x, period), sqrt_p)


# Purpose: Define the function `vwma` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def vwma(close, volume, period: int) -> Array:
    c = _arr(close); v = _arr(volume); n = len(c)
    if period <= 0 or n < period:
        return np.full(n, np.nan)
    out = np.full(n, np.nan)
    for i in range(period - 1, n):
        cv = c[i - period + 1: i + 1] * v[i - period + 1: i + 1]
        out[i] = cv.sum() / max(v[i - period + 1: i + 1].sum(), EPS)
    return _safe(out)


# Purpose: Define the function `smma` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def smma(x, period: int) -> Array:
    """Smoothed MA = modified Wilder MA (RRMC standard)."""
    return ema(x, period, adjust=False)


# Purpose: Define the function `dema` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def dema(x, period: int) -> Array:
    e1 = ema(x, period, adjust=False)
    return 2 * e1 - ema(e1, period, adjust=False)


# Purpose: Define the function `tema` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def tema(x, period: int) -> Array:
    e1 = ema(x, period, adjust=False)
    e2 = ema(e1, period, adjust=False)
    e3 = ema(e2, period, adjust=False)
    return 3 * e1 - 3 * e2 + e3


# Purpose: Define the function `zlema` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def zlema(x, period: int) -> Array:
    """Zero-lag EMA."""
    lag = max(int((period - 1) / 2), 0)
    a = _arr(x)
    if lag == 0:
        return ema(a, period, adjust=False)
    pad = np.full(lag, np.nan)
    src = a[lag:]
    out = np.full_like(a, np.nan, dtype=float)
    out[lag:] = ema(src, period, adjust=False)
    return _safe(out)


# Purpose: Define the function `kama` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def kama(x, period: int = 10, fast: int = 2, slow: int = 30) -> Array:
    a = _arr(x); n = len(a)
    if n < period + 1:
        return np.full(n, np.nan)
    out = np.full(n, np.nan)
    er = np.full(n, np.nan)
    fast_alpha = 2.0 / (fast + 1)
    slow_alpha = 2.0 / (slow + 1)
    direction = np.abs(a - np.concatenate([[np.nan] * 1, a[:-1]]))
    volatility = np.abs(np.diff(a, prepend=a[0]))
    for i in range(period, n):
        change = abs(a[i] - a[i - period])
        vol = volatility[i - period + 1: i + 1].sum()
        er[i] = change / max(vol, EPS)
    out[period] = a[period]
    for i in range(period + 1, n):
        alpha = (er[i] * (fast_alpha - slow_alpha) + slow_alpha) ** 2 if not np.isnan(er[i]) else slow_alpha ** 2
        out[i] = out[i - 1] + alpha * (a[i] - out[i - 1])
    return _safe(out)


# ─── Momentum ───────────────────────────────────────────────────────────────

# Purpose: Define the function `rsi` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def rsi(close, period: int = 14) -> Array:
    a = _arr(close); n = len(a)
    if n < period + 1:
        return np.full(n, np.nan)
    out = np.full(n, np.nan)
    delta = np.diff(a, prepend=a[0])
    gains = np.where(delta > 0, delta, 0.0)
    losses = np.where(delta < 0, -delta, 0.0)
    avg_g = np.full(n, np.nan)
    avg_l = np.full(n, np.nan)
    # Wilder smoothing
    g_init = gains[1:period + 1].mean()
    l_init = losses[1:period + 1].mean()
    avg_g[period] = g_init
    avg_l[period] = l_init
    for i in range(period + 1, n):
        avg_g[i] = (avg_g[i - 1] * (period - 1) + gains[i]) / period
        avg_l[i] = (avg_l[i - 1] * (period - 1) + losses[i]) / period
    rs = np.divide(avg_g, np.where(avg_l > 0, avg_l, EPS), out=np.full(n, np.nan), where=avg_l > 0)
    out = 100 - 100 / (1 + rs)
    return _safe(out)


# Purpose: Define the function `macd` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def macd(close, fast: int = 12, slow: int = 26, signal_period: int = 9) -> Dict[str, Array]:
    ema_f = ema(close, fast, adjust=False)
    ema_s = ema(close, slow, adjust=False)
    mac = ema_f - ema_s
    sig = ema(mac, signal_period, adjust=False)
    hist = mac - sig
    return {"macd": _safe(mac), "signal": _safe(sig), "histogram": _safe(hist)}


# Purpose: Define the function `stochastic` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def stochastic(high, low, close, k_period: int = 14, d_period: int = 3, smooth_k: int = 1) -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    out_k = np.full(n, np.nan)
    for i in range(k_period - 1, n):
        hh = h[i - k_period + 1: i + 1].max()
        ll = l[i - k_period + 1: i + 1].min()
        out_k[i] = 100 * (c[i] - ll) / max(hh - ll, EPS)
    if smooth_k > 1:
        out_k = sma(out_k, smooth_k)
    out_d = sma(out_k, d_period)
    return {"k": _safe(out_k), "d": _safe(out_d)}


# Purpose: Define the function `kdj` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def kdj(high, low, close, n: int = 9, m1: int = 3, m2: int = 3) -> Dict[str, Array]:
    sto = stochastic(high, low, close, k_period=n, d_period=m1, smooth_k=1)
    k = sto["k"]
    d = sto["d"]
    j = 3 * k - 2 * d
    return {"k": _safe(k), "d": _safe(d), "j": _safe(j)}


# Purpose: Define the function `cci` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def cci(high, low, close, period: int = 20, constant: float = 0.015) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    tp = (h + l + c) / 3.0
    sma_tp = sma(tp, period)
    out = np.full(n, np.nan)
    for i in range(period - 1, n):
        mean_dev = np.abs(tp[i - period + 1: i + 1] - sma_tp[i]).mean()
        out[i] = (tp[i] - sma_tp[i]) / (constant * max(mean_dev, EPS))
    return _safe(out)


# Purpose: Define the function `williams_r` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def williams_r(high, low, close, period: int = 14) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    out = np.full(n, np.nan)
    for i in range(period - 1, n):
        hh = h[i - period + 1: i + 1].max()
        ll = l[i - period + 1: i + 1].min()
        out[i] = -100 * (hh - c[i]) / max(hh - ll, EPS)
    return _safe(out)


# Purpose: Define the function `awesome_osc` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def awesome_osc(high, low, fast: int = 5, slow: int = 34) -> Array:
    hl = (_arr(high) + _arr(low)) / 2.0
    return sma(hl, fast) - sma(hl, slow)


# Purpose: Define the function `roc` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def roc(close, period: int = 12) -> Array:
    a = _arr(close); n = len(a)
    if n < period + 1:
        return np.full(n, np.nan)
    out = np.full(n, np.nan)
    out[period:] = (a[period:] - a[:-period]) / np.where(a[:-period] != 0, a[:-period], EPS) * 100
    return _safe(out)


# Purpose: Define the function `tsi` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def tsi(close, long_period: int = 25, short_period: int = 13) -> Array:
    a = _arr(close); n = len(a)
    if n < 2:
        return np.full(n, np.nan)
    pc_inner = np.diff(a)

    def _ema_skip_nan(x, period: int) -> Array:
        """NaN-safe EMA: skips NaN inputs, carries prev forward over NaN runs.
        Avoids the NaN-propagation bug in our main ema() — required for layered
        EMA calls like TSI/KDJ post-smoothing.
        """
        m = len(x)
        alpha = 2.0 / (period + 1.0)
        out = np.full(m, np.nan)
        prev = None
        for i in range(m):
            if np.isnan(x[i]):
                if prev is not None:
                    out[i] = prev
                continue
            if prev is None:
                prev = x[i]
            else:
                prev = x[i] * alpha + prev * (1.0 - alpha)
            out[i] = prev
        return out

    pc_long = _ema_skip_nan(pc_inner, long_period)
    pc_smoothed1_inner = _ema_skip_nan(pc_long, short_period)
    pc_smoothed1 = np.concatenate([[np.nan], pc_smoothed1_inner])

    abs_inner = np.abs(pc_inner)
    abs_long = _ema_skip_nan(abs_inner, long_period)
    abs_smoothed1_inner = _ema_skip_nan(abs_long, short_period)
    abs_smoothed1 = np.concatenate([[np.nan], abs_smoothed1_inner])

    out = 100 * pc_smoothed1 / np.where(abs_smoothed1 != 0, abs_smoothed1, EPS)
    return _safe(out)


# Purpose: Define the function `ultimate_osc` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def ultimate_osc(high, low, close, p1: int = 7, p2: int = 14, p3: int = 28) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    prev_c = np.concatenate([[c[0]], c[:-1]])
    bp = c - np.minimum(l, prev_c)
    tr = np.maximum(h, prev_c) - np.minimum(l, prev_c)
    out = np.full(n, np.nan)
    for i in range(p3 - 1, n):
        avg_p1 = bp[i - p1 + 1: i + 1].sum() / max(tr[i - p1 + 1: i + 1].sum(), EPS)
        avg_p2 = bp[i - p2 + 1: i + 1].sum() / max(tr[i - p2 + 1: i + 1].sum(), EPS)
        avg_p3 = bp[i - p3 + 1: i + 1].sum() / max(tr[i - p3 + 1: i + 1].sum(), EPS)
        out[i] = 100 * (4 * avg_p1 + 2 * avg_p2 + avg_p3) / 7
    return _safe(out)


# ─── Volatility ─────────────────────────────────────────────────────────────

# Purpose: Define the function `bollinger` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def bollinger(close, period: int = 20, stddev: float = 2.0) -> Dict[str, Array]:
    mid = sma(close, period)
    a = _arr(close); n = len(a)
    upper = np.full(n, np.nan)
    lower = np.full(n, np.nan)
    for i in range(period - 1, n):
        sd = a[i - period + 1: i + 1].std(ddof=0)
        u = mid[i] + stddev * sd
        l = mid[i] - stddev * sd
        upper[i] = u
        lower[i] = l
    pct = (a - lower) / np.where(upper - lower > 0, upper - lower, EPS)
    return {"middle": _safe(mid), "upper": _safe(upper), "lower": _safe(lower), "pct_b": _safe(pct)}


# Purpose: Define the function `atr` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def atr(high, low, close, period: int = 14) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    if n < 2:
        return np.full(n, np.nan)
    prev_c = np.concatenate([[c[0]], c[:-1]])
    tr = np.maximum.reduce([h, prev_c]) - np.minimum.reduce([l, prev_c])
    out = np.full(n, np.nan)
    out[period - 1] = tr[:period].mean() if period <= n else np.nan
    for i in range(period, n):
        out[i] = (out[i - 1] * (period - 1) + tr[i]) / period
    return _safe(out)


# Purpose: Define the function `keltner` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def keltner(high, low, close, ema_period: int = 20, atr_period: int = 10, mult: float = 2.0) -> Dict[str, Array]:
    mid = ema(close, ema_period, adjust=False)
    a = atr(high, low, close, atr_period)
    return {"middle": _safe(mid), "upper": _safe(mid + mult * a), "lower": _safe(mid - mult * a)}


# Purpose: Define the function `donchian` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def donchian(high, low, period: int = 20) -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); n = len(h)
    upper = np.full(n, np.nan)
    lower = np.full(n, np.nan)
    for i in range(period - 1, n):
        upper[i] = h[i - period + 1: i + 1].max()
        lower[i] = l[i - period + 1: i + 1].min()
    return {"upper": _safe(upper), "lower": _safe(lower), "middle": _safe((upper + lower) / 2)}


# Purpose: Define the function `chaikin_vol` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def chaikin_vol(high, low, ema_period: int = 10) -> Array:
    """EMA of (H-L) — Chaikin's volatility smoothing."""
    hl = _arr(high) - _arr(low)
    return _safe(ema(hl, ema_period, adjust=False))


# Purpose: Define the function `ui` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def ui(close, period: int = 14) -> Array:
    a = _arr(close); n = len(a)
    if n < period + 1:
        return np.full(n, np.nan)
    out = np.full(n, np.nan)
    for i in range(period, n):
        up_sum = 0.0
        down_sum = 0.0
        for j in range(i - period + 1, i + 1):
            ch = a[j] - a[j - 1]
            if ch > 0:
                up_sum += ch
            else:
                down_sum -= ch
        out[i] = 100 * up_sum / max(up_sum + down_sum, EPS)
    return _safe(out)


# Purpose: Define the function `cvi` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def cvi(high, low, ema_period: int = 10) -> Array:
    """Chaikin's Volatility Index = ((EMA(H-L) - prev_EMA) / prev_EMA) * 100."""
    h = _arr(high); l = _arr(low); n = len(h)
    if n < ema_period + 1:
        return np.full(n, np.nan)
    raw = h - l
    ema_v = ema(raw, ema_period, adjust=False)
    prev = np.concatenate([np.full(1, np.nan), ema_v[:-1]])
    out = 100 * (ema_v - prev) / np.where(prev != 0, prev, EPS)
    out[0] = np.nan
    return _safe(out)


# ─── Volume ──────────────────────────────────────────────────────────────────

# Purpose: Define the function `obv` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def obv(close, volume) -> Array:
    c = _arr(close); v = _arr(volume); n = len(c)
    if n == 0:
        return np.array([], dtype=float)
    out = np.zeros(n)
    sign = np.sign(np.diff(c, prepend=c[0]))
    out[0] = 0
    out[1:] = (sign[1:] * v[1:]).cumsum()
    return _safe(out)


# Purpose: Define the function `mfi` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def mfi(high, low, close, volume, period: int = 14) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); v = _arr(volume); n = len(c)
    if n < period + 1:
        return np.full(n, np.nan)
    tp = (h + l + c) / 3.0
    mf = tp * v
    out = np.full(n, np.nan)
    for i in range(period, n):
        pos = mf[i - period + 1: i + 1][tp[i - period + 1: i + 1] > tp[i - period: i]]
        neg = mf[i - period + 1: i + 1][tp[i - period + 1: i + 1] < tp[i - period: i]]
        if neg.sum() == 0:
            out[i] = 100 if pos.sum() > 0 else 50
        else:
            out[i] = 100 - 100 / (1 + pos.sum() / max(neg.sum(), EPS))
    return _safe(out)


# Purpose: Define the function `adl` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def adl(high, low, close, volume) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); v = _arr(volume); n = len(c)
    if n == 0:
        return np.array([], dtype=float)
    mfm = np.where((h - l) > 0, ((c - l) - (h - c)) / np.where((h - l) > 0, (h - l), EPS), 0.0)
    ad_vol = mfm * v
    return _safe(np.cumsum(ad_vol))


# Purpose: Define the function `cmf` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def cmf(high, low, close, volume, period: int = 20) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); v = _arr(volume); n = len(c)
    if n < period:
        return np.full(n, np.nan)
    mfv = np.where((h - l) > 0, (((c - l) - (h - c)) / np.where((h - l) > 0, (h - l), EPS)) * v, 0.0)
    out = np.full(n, np.nan)
    vol_sum_p = np.full(n, np.nan)
    cum_vol = np.cumsum(mfv)
    cum_v = np.cumsum(v)
    for i in range(period - 1, n):
        out[i] = (cum_vol[i] - (cum_vol[i - period] if i >= period else 0)) / max(cum_v[i] - (cum_v[i - period] if i >= period else 0), EPS)
    return _safe(out)


# Purpose: Define the function `vwap_series` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def vwap_series(high, low, close, volume, period: int = 14) -> Array:
    h = _arr(high); l = _arr(low); c = _arr(close); v = _arr(volume); n = len(c)
    tp = (h + l + c) / 3.0
    out = np.full(n, np.nan)
    for i in range(period - 1, n):
        num = (tp[i - period + 1: i + 1] * v[i - period + 1: i + 1]).sum()
        den = max(v[i - period + 1: i + 1].sum(), EPS)
        out[i] = num / den
    return _safe(out)


# Purpose: Define the function `pvt` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def pvt(close, volume) -> Array:
    c = _arr(close); v = _arr(volume); n = len(c)
    if n == 0:
        return np.array([], dtype=float)
    out = np.zeros(n)
    for i in range(1, n):
        roc = (c[i] - c[i - 1]) / max(c[i - 1], EPS)
        out[i] = out[i - 1] + v[i] * roc
    return _safe(out)


# Purpose: Define the function `nvi` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def nvi(close, volume) -> Array:
    c = _arr(close); v = _arr(volume); n = len(c)
    if n == 0:
        return np.array([], dtype=float)
    out = np.full(n, 1000.0)
    for i in range(1, n):
        if v[i] < v[i - 1]:
            out[i] = out[i - 1] * (c[i] / max(c[i - 1], EPS))
        else:
            out[i] = out[i - 1]
    return _safe(out)


# Purpose: Define the function `pvi` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def pvi(close, volume) -> Array:
    c = _arr(close); v = _arr(volume); n = len(c)
    if n == 0:
        return np.array([], dtype=float)
    out = np.full(n, 1000.0)
    for i in range(1, n):
        if v[i] > v[i - 1]:
            out[i] = out[i - 1] * (c[i] / max(c[i - 1], EPS))
        else:
            out[i] = out[i - 1]
    return _safe(out)


# Purpose: Define the function `vpt` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def vpt(close, volume) -> Array:
    c = _arr(close); v = _arr(volume); n = len(c)
    if n == 0:
        return np.array([], dtype=float)
    out = np.zeros(n)
    for i in range(1, n):
        out[i] = out[i - 1] + v[i] * ((c[i] - c[i - 1]) / max(c[i - 1], EPS))
    return _safe(out)


# Purpose: Define the function `eom` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def eom(high, low, volume, period: int = 14) -> Array:
    h = _arr(high); l = _arr(low); v = _arr(volume); n = len(h)
    if n < 2:
        return np.full(n, np.nan)
    dm = ((h + l) / 2 - (np.concatenate([[h[0]], h[:-1]]) + np.concatenate([[l[0]], l[:-1]])) / 2)
    br = v / np.where((h - l) > 0, (h - l), EPS)
    em = dm / np.where(br > 0, br, EPS)
    return _safe(sma(em, period))


# ─── Trend / Strength ────────────────────────────────────────────────────────

# Purpose: Define the function `adx` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def adx(high, low, close, period: int = 14) -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    if n < period * 2:
        empty = np.full(n, np.nan)
        return {"adx": empty, "plus_di": empty, "minus_di": empty}
    up = h - np.concatenate([[h[0]], h[:-1]])
    dn = np.concatenate([[l[0]], l[:-1]]) - l
    plus_dm = np.where((up > dn) & (up > 0), up, 0.0)
    minus_dm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = np.maximum.reduce([h, np.concatenate([[c[0]], c[:-1]])]) - np.minimum.reduce([l, np.concatenate([[c[0]], c[:-1]])])
    atr_smooth = np.full(n, np.nan)
    sum_tr = np.full(n, np.nan)
    sum_p = np.full(n, np.nan)
    sum_m = np.full(n, np.nan)
    if n > period:
        atr_smooth[period - 1] = tr[:period].mean()
        sum_tr[period - 1] = tr[:period].sum()
        sum_p[period - 1] = plus_dm[:period].sum()
        sum_m[period - 1] = minus_dm[:period].sum()
    for i in range(period, n):
        atr_smooth[i] = atr_smooth[i - 1] - atr_smooth[i - 1] / period + tr[i]
        sum_tr[i] = sum_tr[i - 1] - sum_tr[i - 1] / period + tr[i]
        sum_p[i] = sum_p[i - 1] - sum_p[i - 1] / period + plus_dm[i]
        sum_m[i] = sum_m[i - 1] - sum_m[i - 1] / period + minus_dm[i]
    plus_di = 100 * sum_p / np.where(sum_tr > 0, sum_tr, EPS)
    minus_di = 100 * sum_m / np.where(sum_tr > 0, sum_tr, EPS)
    dx = 100 * np.abs(plus_di - minus_di) / np.where((plus_di + minus_di) > 0, (plus_di + minus_di), EPS)
    adx_out = ema(dx, period, adjust=False)
    return {"adx": _safe(adx_out), "plus_di": _safe(plus_di), "minus_di": _safe(minus_di)}


# Purpose: Define the function `ichimoku` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def ichimoku(high, low, close, conv=9, base=26, span_b=52, displ=26) -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    def _mid(period):
        out = np.full(n, np.nan)
        for i in range(period - 1, n):
            out[i] = (h[i - period + 1: i + 1].max() + l[i - period + 1: i + 1].min()) / 2.0
        return out
    conv_line = _mid(conv)
    base_line = _mid(base)
    span_a = (conv_line + base_line) / 2.0
    span_b_line = _mid(span_b)
    # Project into the future by `displ` bars
    pad = np.full(displ, np.nan)
    lead_a = np.concatenate([span_a[displ:], pad])
    lead_b = np.concatenate([span_b_line[displ:], pad])
    # Chikou = close lagged forward by `displ` periods; length always n.
    chikou = np.full((2, n), np.nan)
    lag = min(displ, n - 1)
    if lag < n:
        chikou[0, lag:] = c[: n - lag]
    # Span A/B lead forward by `displ` periods; length always n.
    lead_a = np.full(n, np.nan)
    lead_b = np.full(n, np.nan)
    if displ < n:
        lead_a[: n - displ] = span_a[displ:]
        lead_b[: n - displ] = span_b_line[displ:]
    return {
        "tenkan": _safe(conv_line), "kijun": _safe(base_line),
        "senkou_a": _safe(lead_a), "senkou_b": _safe(lead_b),
        "chikou": _safe(chikou[0]),
    }


# Purpose: Define the function `psar` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def psar(high, low, af_start: float = 0.02, af_increment: float = 0.02, af_max: float = 0.2) -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); n = len(h)
    if n < 2:
        return {"psar": np.full(n, np.nan), "trend": np.full(n, np.nan)}
    psar_v = np.full(n, np.nan)
    trend = np.full(n, np.nan)  # 1 up, -1 down
    af = af_start
    ep = h[0]
    is_up = True
    psar_v[0] = l[0]
    trend[0] = 1
    for i in range(1, n):
        prev_psar = psar_v[i - 1]
        prev_is_up = is_up
        if is_up:
            cur_psar = prev_psar + af * (ep - prev_psar)
            cur_psar = min(cur_psar, l[i - 1], l[i])
            if l[i] < cur_psar:
                is_up = False
                cur_psar = ep
                af = af_start
                ep = l[i]
            else:
                if h[i] > ep:
                    ep = h[i]
                    af = min(af + af_increment, af_max)
        else:
            cur_psar = prev_psar + af * (ep - prev_psar)
            cur_psar = max(cur_psar, h[i - 1], h[i])
            if h[i] > cur_psar:
                is_up = True
                cur_psar = ep
                af = af_start
                ep = h[i]
            else:
                if l[i] < ep:
                    ep = l[i]
                    af = min(af + af_increment, af_max)
        psar_v[i] = cur_psar
        trend[i] = 1 if is_up else -1
    return {"psar": _safe(psar_v), "trend": _safe(trend)}


# Purpose: Define the function `supertrend` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def supertrend(high, low, close, period: int = 10, mult: float = 3.0) -> Dict[str, Array]:
    a = atr(high, low, close, period)
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    hl2 = (h + l) / 2.0
    upper = hl2 + mult * a
    lower = hl2 - mult * a
    final_upper = np.full(n, np.nan)
    final_lower = np.full(n, np.nan)
    trend = np.full(n, np.nan)
    for i in range(period, n):
        final_upper[i] = upper[i] if (np.isnan(final_upper[i - 1]) or upper[i] < final_upper[i - 1] or c[i - 1] > final_upper[i - 1]) else final_upper[i - 1]
        final_lower[i] = lower[i] if (np.isnan(final_lower[i - 1]) or lower[i] > final_lower[i - 1] or c[i - 1] < final_lower[i - 1]) else final_lower[i - 1]
        trend[i] = 1 if c[i] > final_upper[i - 1] else -1
    st = np.where(trend == 1, final_lower, final_upper)
    return {"supertrend": _safe(st), "trend": _safe(trend)}


# Purpose: Define the function `aroon` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def aroon(high, low, period: int = 25) -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); n = len(h)
    out_up = np.full(n, np.nan)
    out_dn = np.full(n, np.nan)
    for i in range(period, n):
        hh_idx = int(np.argmax(h[i - period + 1: i + 1]))
        ll_idx = int(np.argmin(l[i - period + 1: i + 1]))
        ago_up = period - hh_idx
        ago_dn = period - ll_idx
        out_up[i] = 100 * (period - ago_up) / period
        out_dn[i] = 100 * (period - ago_dn) / period
    return {"aroon_up": _safe(out_up), "aroon_down": _safe(out_dn)}


# Purpose: Define the function `vortex` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def vortex(high, low, close, period: int = 14) -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    if n < period + 1:
        empty = np.full(n, np.nan)
        return {"plus_vi": empty, "minus_vi": empty}
    tr = np.maximum.reduce([h, np.concatenate([[c[0]], c[:-1]])]) - np.minimum.reduce([l, np.concatenate([[c[0]], c[:-1]])])
    vm_plus = np.abs(h - np.concatenate([[l[0]], l[:-1]]))
    vm_minus = np.abs(l - np.concatenate([[h[0]], h[:-1]]))
    out_p = np.full(n, np.nan)
    out_m = np.full(n, np.nan)
    for i in range(period, n):
        sum_tr = tr[i - period + 1: i + 1].sum()
        out_p[i] = vm_plus[i - period + 1: i + 1].sum() / max(sum_tr, EPS)
        out_m[i] = vm_minus[i - period + 1: i + 1].sum() / max(sum_tr, EPS)
    return {"plus_vi": _safe(out_p), "minus_vi": _safe(out_m)}


# Purpose: Define the function `dpo` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def dpo(close, period: int = 20) -> Array:
    a = _arr(close); n = len(a)
    shift = int(period / 2) + 1
    sma_v = sma(a, period)
    out = np.full(n, np.nan)
    for i in range(period - 1 + shift, n):
        out[i - shift] = a[i - shift] - sma_v[i]
    return _safe(out)


# Purpose: Define the function `mass_index` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def mass_index(high, low, period: int = 25, ema_period: int = 9) -> Array:
    h = _arr(high); l = _arr(low); n = len(h)
    if n < period + ema_period:
        return np.full(n, np.nan)
    hl_range = h - l
    ema1 = ema(hl_range, ema_period, adjust=False)
    ema2 = ema(ema1, ema_period, adjust=False)
    ratio = np.where((ema2 != 0) & np.isfinite(ema2), ema1 / ema2, np.nan)
    # Recursive cumulative sum of the period's ratios.
    out = np.full(n, np.nan)
    cum = np.zeros(n)
    for i in range(1, n):
        cum[i] = cum[i - 1] + (ratio[i] if not np.isnan(ratio[i]) else 0.0)
    # Window of size `period` ending at i: cum[i] - cum[i-period]
    for i in range(period, n):
        out[i] = cum[i] - cum[i - period]
    return _safe(out)


# Purpose: Define the function `trix` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def trix(close, period: int = 15) -> Array:
    e1 = ema(close, period, adjust=False)
    e2 = ema(e1, period, adjust=False)
    e3 = ema(e2, period, adjust=False)
    e3p = np.concatenate([[np.nan], e3[:-1]]) if len(e3) > 1 else np.full_like(e3, np.nan)
    out = np.where(e3p != 0, 100 * (e3 - e3p) / np.where(e3p != 0, e3p, EPS), np.nan)
    return _safe(out)


# ─── Support / Resistance / Breadth ─────────────────────────────────────────

# Purpose: Define the function `pivot_points` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def pivot_points(high, low, close, pivot_type: str = "standard") -> Dict[str, Array]:
    h = _arr(high); l = _arr(low); c = _arr(close); n = len(c)
    if n < 2:
        empty = np.full(n, np.nan)
        return {"pp": empty, "r1": empty, "r2": empty, "r3": empty, "s1": empty, "s2": empty, "s3": empty}
    prev_h = np.concatenate([[h[0]], h[:-1]])
    prev_l = np.concatenate([[l[0]], l[:-1]])
    prev_c = np.concatenate([[c[0]], c[:-1]])
    pp = (prev_h + prev_l + prev_c) / 3.0
    if pivot_type == "fibonacci":
        r1 = pp + 0.382 * (prev_h - prev_l)
        r2 = pp + 0.618 * (prev_h - prev_l)
        r3 = pp + 1.000 * (prev_h - prev_l)
        s1 = pp - 0.382 * (prev_h - prev_l)
        s2 = pp - 0.618 * (prev_h - prev_l)
        s3 = pp - 1.000 * (prev_h - prev_l)
    else:  # standard/Camarilla
        r1 = 2 * pp - prev_l
        s1 = 2 * pp - prev_h
        r2 = pp + (prev_h - prev_l)
        s2 = pp - (prev_h - prev_l)
        r3 = prev_h + 2 * (pp - prev_l)
        s3 = prev_l - 2 * (prev_h - pp)
    return {"pp": _safe(pp), "r1": _safe(r1), "r2": _safe(r2), "r3": _safe(r3),
            "s1": _safe(s1), "s2": _safe(s2), "s3": _safe(s3)}


# Purpose: Define the function `fibonacci_retracements` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def fibonacci_retracements(hi: float, lo: float, levels=(0.236, 0.382, 0.5, 0.618, 0.786)) -> Dict[str, float]:
    span = hi - lo
    return {f"level_{lvl:.3f}".replace(".", "_"): lo + span * lvl for lvl in levels}


# Purpose: Define the function `ad_line` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def ad_line(closes, advances, declines) -> Array:
    """Accumulation/Distribution Line. advances/declines are 1-D counts (breadth)."""
    a = _arr(advances); d = _arr(declines); n = len(a)
    out = np.zeros(n)
    out[0] = a[0] - d[0]
    for i in range(1, n):
        out[i] = out[i - 1] + a[i] - d[i]
    return _safe(out)


# Purpose: Define the function `mcclellan_summation` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def mcclellan_summation(advances, declines, ema_period_a: int = 19, ema_period_b: int = 39) -> Array:
    """McClellan Oscillator (EMA_a − EMA_b of A-D), then summation."""
    ad = advances - declines
    ema_a = ema(_arr(ad), ema_period_a, adjust=False)
    ema_b = ema(_arr(ad), ema_period_b, adjust=False)
    osc = ema_a - ema_b
    return _safe(np.cumsum(osc))
