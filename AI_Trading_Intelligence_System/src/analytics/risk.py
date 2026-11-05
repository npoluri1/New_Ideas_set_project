"""Risk + portfolio metrics — pure numpy, no external deps.

All functions accept flat 1-D numpy arrays of returns or prices and return a
scalar (or matrix for correlation_matrix). Annualize factor: 252 trading days;
crypto/fx use 365.
"""
# AUTO-DOCUMENTATION: logical comments: src/analytics/risk.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations
import numpy as np
from typing import Dict, Iterable, Optional

Array = np.ndarray
EPS = 1e-12
DEFAULT_FREQ = 252  # trading days per year


# Purpose: Define the function `_arr` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _arr(x) -> Array:
    a = np.asarray(x, dtype=float)
    if a.ndim != 1:
        a = a.flatten()
    return a


# Purpose: Define the function `annualize_factor` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def annualize_factor(periods_per_year: int = DEFAULT_FREQ) -> int:
    return int(periods_per_year)


# Purpose: Define the function `returns_from_prices` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def returns_from_prices(prices, method: str = "log") -> Array:
    """Compute returns from a price series. method ∈ {'log','simple'}."""
    p = _arr(prices); n = len(p)
    if n < 2:
        return np.array([], dtype=float)
    if method == "log":
        out = np.diff(np.log(np.where(p > 0, p, EPS)))
    else:
        out = np.diff(p) / np.where(p[:-1] != 0, p[:-1], EPS)
    return out


# ─── Return adjustments ──────────────────────────────────────────────────────

# Purpose: Define the function `downside_deviation` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def downside_deviation(returns, mar: float = 0.0, periods_per_year: int = DEFAULT_FREQ) -> float:
    r = _arr(returns)
    below = np.minimum(r - mar, 0.0)
    dd = np.sqrt((below ** 2).mean()) * np.sqrt(periods_per_year)
    return float(dd)


# Purpose: Define the function `tracking_error` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def tracking_error(returns, benchmark_returns, periods_per_year: int = DEFAULT_FREQ) -> float:
    diff = _arr(returns) - _arr(benchmark_returns)
    return float(diff.std(ddof=1) * np.sqrt(periods_per_year))


# Purpose: Define the function `annualize_returns` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def annualize_returns(total_return: float, periods: int, periods_per_year: int = DEFAULT_FREQ) -> float:
    if periods <= 0:
        return 0.0
    return float((1 + total_return) ** (periods_per_year / periods) - 1.0)


# ─── Risk-adjusted ratios ────────────────────────────────────────────────────

# Purpose: Define the function `sharpe` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def sharpe(returns, risk_free: float = 0.0, periods_per_year: int = DEFAULT_FREQ) -> float:
    r = _arr(returns)
    excess = r - risk_free / periods_per_year
    sd = excess.std(ddof=1)
    return float(excess.mean() / max(sd, EPS) * np.sqrt(periods_per_year))


# Purpose: Define the function `sortino` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def sortino(returns, risk_free: float = 0.0, periods_per_year: int = DEFAULT_FREQ) -> float:
    r = _arr(returns)
    excess = r - risk_free / periods_per_year
    dd = downside_deviation(excess, mar=0.0, periods_per_year=1)
    return float(excess.mean() * np.sqrt(periods_per_year) / max(dd, EPS))


# Purpose: Define the function `calmar` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def calmar(returns, max_periods_per_year: int = DEFAULT_FREQ) -> float:
    r = _arr(returns)
    if len(r) == 0:
        return 0.0
    cum = float(np.prod(1 + r))
    years = len(r) / max_periods_per_year if max_periods_per_year else 1
    if years == 0:
        return 0.0
    annualized = cum ** (1 / years) - 1
    dd = max_drawdown(r)
    return float(annualized / max(abs(dd), EPS))


# Purpose: Define the function `treynor` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def treynor(returns, market_returns, risk_free: float = 0.0, periods_per_year: int = DEFAULT_FREQ) -> float:
    r = _arr(returns); m = _arr(market_returns)
    er = r - risk_free / periods_per_year
    em = m - risk_free / periods_per_year
    b = beta(r, m)
    return float(er.mean() * periods_per_year / max(b, EPS))


# Purpose: Define the function `information_ratio` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def information_ratio(returns, benchmark_returns, periods_per_year: int = DEFAULT_FREQ) -> float:
    diff = _arr(returns) - _arr(benchmark_returns)
    return float(diff.mean() * periods_per_year / max(diff.std(ddof=1), EPS))


# ─── Drawdowns / VaR ─────────────────────────────────────────────────────────

# Purpose: Define the function `max_drawdown` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def max_drawdown(returns_or_prices) -> float:
    """Returns a fractional drawdown (e.g. -0.20 means 20% drawdown)."""
    arr = _arr(returns_or_prices)
    if len(arr) == 0:
        return 0.0
    # If the array looks like returns (small numbers, possibly negative),
    # convert to equity curve first.
    if np.nanmax(np.abs(arr)) < 5.0 and arr.min() >= -1.0:
        equity = np.cumprod(1 + arr)
    else:
        equity = arr
    peak = np.maximum.accumulate(equity)
    dd = (equity - peak) / np.where(peak != 0, peak, EPS)
    return float(dd.min())


# Purpose: Define the function `var_historic` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def var_historic(returns, confidence: float = 0.95) -> float:
    """Historical Value at Risk — quantile of returns (loss expressed positive)."""
    r = _arr(returns)
    if len(r) == 0:
        return 0.0
    q = np.quantile(r, 1 - confidence)
    return float(-q)  # positive number = loss


# Purpose: Define the function `var_parametric` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def var_parametric(returns, confidence: float = 0.95) -> float:
    """Parametric (Gaussian) VaR."""
    r = _arr(returns)
    if len(r) == 0:
        return 0.0
    mu = r.mean()
    sd = r.std(ddof=1)
    # two-sided z-score for the given confidence
    z = {0.90: 1.2816, 0.95: 1.6449, 0.99: 2.3263}.get(confidence, 1.6449)
    return float(-(mu - z * sd))


# Purpose: Define the function `cvar` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def cvar(returns, confidence: float = 0.95) -> float:
    """CVaR / Expected Shortfall under Gaussian assumption."""
    r = _arr(returns)
    if len(r) == 0:
        return 0.0
    mu = r.mean()
    sd = r.std(ddof=1)
    # phi(z) / (1 - confidence) where phi is standard-normal PDF
    from math import sqrt, exp, pi, erf
    z_map = {0.90: 1.2816, 0.95: 1.6449, 0.99: 2.3263}
    z = z_map.get(confidence, 1.6449)
    pdf_z = exp(-0.5 * z * z) / sqrt(2 * pi)
    return float(-(mu - sd * pdf_z / (1 - confidence)))


# Purpose: Define the function `cvar_historic` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def cvar_historic(returns, confidence: float = 0.95) -> float:
    """Expected shortfall — average of the worst (1-conf) tail."""
    r = _arr(returns)
    if len(r) == 0:
        return 0.0
    cutoff = int(np.floor(len(r) * (1 - confidence)))
    if cutoff == 0:
        return float(-r.min())
    tail = np.sort(r)[:cutoff]
    return float(-tail.mean())


# ─── Market-relative ─────────────────────────────────────────────────────────

# Purpose: Define the function `beta` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def beta(returns, market_returns) -> float:
    r = _arr(returns); m = _arr(market_returns)
    if len(r) == 0:
        return 1.0
    cov = np.cov(r, m, ddof=1)[0, 1]
    var = np.var(m, ddof=1)
    return float(cov / max(var, EPS))


# Purpose: Define the function `alpha` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def alpha(returns, market_returns, risk_free: float = 0.0, periods_per_year: int = DEFAULT_FREQ) -> float:
    r = _arr(returns); m = _arr(market_returns)
    if len(r) == 0:
        return 0.0
    b = beta(r, m)
    mean_r = r.mean() * periods_per_year
    mean_m = m.mean() * periods_per_year
    rf = risk_free
    return float(mean_r - (rf + b * (mean_m - rf)))


# ─── Portfolio exposure / concentration ──────────────────────────────────────

# Purpose: Define the function `gross_exposure` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def gross_exposure(weights) -> float:
    """Sum of absolute weights in a portfolio (long + short)."""
    w = np.asarray(list(weights), dtype=float)
    return float(np.abs(w).sum())


# Purpose: Define the function `net_exposure` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def net_exposure(weights) -> float:
    w = np.asarray(list(weights), dtype=float)
    return float(w.sum())


# Purpose: Define the function `hhi_concentration` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def hhi_concentration(weights) -> float:
    """Herfindahl-Hirschman Index — sum of squared weights. Higher = more concentrated."""
    w = np.asarray(list(weights), dtype=float)
    total = np.abs(w).sum()
    if total <= 0:
        return 0.0
    p = w / total
    return float((p ** 2).sum())


# ─── Correlation matrix ──────────────────────────────────────────────────────

# Purpose: Define the function `correlation_matrix` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def correlation_matrix(returns_dict: Dict[str, Array]) -> Dict[str, Any]:
    """Compute pairwise correlation matrix for a dict of {name: returns_array}."""
    if not returns_dict:
        return {"names": [], "matrix": []}
    names = list(returns_dict.keys())
    # Trim to common length
    n = min(len(_arr(v)) for v in returns_dict.values())
    if n < 2:
        return {"names": names, "matrix": [[1.0 if i == j else 0.0 for j in range(len(names))] for i in range(len(names))]}
    mat = np.full((len(names), len(names)), np.nan)
    arrs = {name: _arr(v)[-n:] for name, v in returns_dict.items()}
    for i, a in enumerate(names):
        for j, b in enumerate(names):
            if i == j:
                mat[i, j] = 1.0
            else:
                mat[i, j] = np.corrcoef(arrs[a], arrs[b])[0, 1] if arrs[a].std() > EPS and arrs[b].std() > EPS else np.nan
    return {"names": names, "matrix": np.where(np.isnan(mat), 0.0, mat).tolist(), "n_periods": n}


# ─── Aggregate portfolio report ──────────────────────────────────────────────

# Purpose: Define the function `portfolio_metrics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def portfolio_metrics(returns, benchmark_returns=None, risk_free: float = 0.0) -> Dict[str, float]:
    """One-shot portfolio analytics bundle."""
    r = _arr(returns)
    if len(r) == 0:
        return {}
    out = {
        "n_periods": int(len(r)),
        "mean_return": float(r.mean()),
        "std_return": float(r.std(ddof=1)),
        "sharpe": sharpe(r, risk_free=risk_free),
        "sortino": sortino(r, risk_free=risk_free),
        "calmar": calmar(r),
        "max_drawdown": max_drawdown(r),
        "var_95": var_historic(r, 0.95),
        "var_99": var_historic(r, 0.99),
        "cvar_95": cvar_historic(r, 0.95),
        "annualized_vol": float(r.std(ddof=1) * np.sqrt(DEFAULT_FREQ)),
    }
    if benchmark_returns is not None and len(_arr(benchmark_returns)) == len(r):
        bm = _arr(benchmark_returns)
        out["beta"] = beta(r, bm)
        out["alpha"] = alpha(r, bm, risk_free=risk_free)
        out["tracking_error"] = tracking_error(r, bm)
        out["information_ratio"] = information_ratio(r, bm)
    return out
