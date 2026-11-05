"""Analytics package — vectorized technical indicators + risk/portfolio metrics.

All functions are pure numpy and operate on OHLCV 1-D arrays. Pure-python
implementations; no pandas / TA-Lib required. Each indicator accepts a
close/high/low/volume numpy array and returns a same-shape (or trimmed) array
or value.

Usage:
    from src.analytics import sma, rsi, macd, bollinger, sharpe, max_drawdown, portfolio_metrics
"""
# AUTO-DOCUMENTATION: logical comments: src/analytics/__init__.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from .technicals import (
    sma, ema, wma, hma, vwma, smma, dema, tema, zlema, kama,
    rsi, macd, stochastic, kdj, cci, williams_r, awesome_osc, roc, tsi, ultimate_osc,
    bollinger, atr, keltner, donchian, chaikin_vol, ui, cvi,
    obv, mfi, adl, cmf, vwap_series, pvt, nvi, pvi, vpt, eom,
    adx, ichimoku, psar, supertrend, aroon, vortex, dpo, mass_index, trix,
    pivot_points, fibonacci_retracements, ad_line, mcclellan_summation,
)
from .risk import (
    sharpe, sortino, calmar, treynor, information_ratio,
    max_drawdown, var_historic, var_parametric, cvar, cvar_historic, downside_deviation,
    beta, alpha, tracking_error,
    gross_exposure, net_exposure, hhi_concentration,
    correlation_matrix, returns_from_prices, annualize_factor, portfolio_metrics,
)

__all__ = [
    "sma", "ema", "wma", "hma", "vwma", "smma", "dema", "tema", "zlema", "kama",
    "rsi", "macd", "stochastic", "kdj", "cci", "williams_r", "awesome_osc", "roc", "tsi", "ultimate_osc",
    "bollinger", "atr", "keltner", "donchian", "chaikin_vol", "ui", "cvi",
    "obv", "mfi", "adl", "cmf", "vwap_series", "pvt", "nvi", "pvi", "vpt", "eom",
    "adx", "ichimoku", "psar", "supertrend", "aroon", "vortex", "dpo", "mass_index", "trix",
    "pivot_points", "fibonacci_retracements", "ad_line", "mcclellan_summation",
    "sharpe", "sortino", "calmar", "treynor", "information_ratio",
    "max_drawdown", "var_historic", "var_parametric", "cvar", "cvar_historic",
    "beta", "alpha", "tracking_error", "downside_deviation",
    "gross_exposure", "net_exposure", "hhi_concentration",
    "correlation_matrix", "returns_from_prices", "annualize_factor",
    "portfolio_metrics",
]
