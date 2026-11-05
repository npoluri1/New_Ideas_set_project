"""
Equity curve, drawdown and performance analytics for the paper account.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/equity.py
# Purpose: Simulate a deterministic paper-account equity curve from hash-seeded daily returns
# and expose drawdown, daily P&L history, performance metrics and monthly-return tables.
# The curve is anchored so its final point equals the live account value (cash + holdings + positions).
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from src.broker import margin
from src.broker.engine import BROKER, quote
from src.broker.hashutil import hash32

_TRADING_YEAR = 252


# Purpose: Return the most recent trading days (Mon-Fri), oldest first, ending today.
def _trading_days(num_points: int) -> List[Any]:
    days = []
    d = datetime.now(timezone.utc).date()
    while len(days) < num_points:
        if d.weekday() < 5:
            days.append(d)
        d -= timedelta(days=1)
    return list(reversed(days))


# Purpose: Deterministic daily return (decimal) for a trading day — two hash seeds drive a
# Box-Muller normal sample clamped to +/-3 sigma so the walk avoids absurd single-day moves.
def _daily_return(day: Any) -> float:
    h1 = hash32(f"eqret:{day.isoformat()}")
    h2 = hash32(f"eqret2:{day.isoformat()}")
    u1 = (h1 % 100000) / 100000.0 + 5e-7
    u2 = (h2 % 100000) / 100000.0
    z = math.sqrt(-2.0 * math.log(u1)) * math.cos(2.0 * math.pi * u2)
    z = max(-3.0, min(3.0, z))
    return 0.0008 + 0.012 * z


# Purpose: Current paper-account value in USD: cash converted to USD + MTM holdings + positions.
def _portfolio_value() -> float:
    cash = margin.usd_value_cash(BROKER)
    holdings = 0.0
    for sym, h in BROKER.holdings.items():
        holdings += h["qty"] * quote(sym)["last"] * margin.fx_to_usd(h["currency"])
    positions = 0.0
    for pos in BROKER.positions.values():
        positions += pos["qty"] * pos["last"] * pos.get("fx", 1.0)
    return cash + holdings + positions


# Purpose: Starting (seed) account value in USD — the anchor the compounded equity walk grows
# from so the curve ends exactly at the live account value.
# Important: evaluated once at import while the BrokerState is still seed-fresh; reset_state()
# restores the same seed book, so the anchor stays stable across tests and sessions.
_START_CAPITAL: float = round(_portfolio_value(), 2)


# Purpose: Build the anchored equity series. A constant daily drift (delta) is derived so the
# compounded walk ends exactly at the live account value while preserving the market shape.
def _equity_series(num_points: int):
    days = _trading_days(num_points)
    raw = [_daily_return(d) for d in days]
    target = _portfolio_value()
    delta = (target / _START_CAPITAL) ** (1.0 / num_points) - 1.0 if num_points else 0.0
    rets = [(1.0 + r) * (1.0 + delta) - 1.0 for r in raw]
    value = _START_CAPITAL
    curve: List[Dict[str, Any]] = []
    for d, r in zip(days, rets):
        value = value * (1.0 + r)
        curve.append({"date": d.isoformat(), "value": round(value, 2), "dailyReturnPct": round(r * 100.0, 3)})
    return days, rets, curve


def equity_curve(num_points: int = 90) -> Dict[str, Any]:
    """
    Purpose: Synthetic equity curve over the last N trading days with realistic hash-seeded
    daily returns for the paper account.
    Important: reproducible for a given day; the final point equals the live account value.
    """
    days, rets, curve = _equity_series(num_points)
    values = [c["value"] for c in curve]
    return {
        "accountId": BROKER.account_id,
        "currency": "USD",
        "startValue": values[0],
        "endValue": values[-1],
        "startDate": days[0].isoformat(),
        "endDate": days[-1].isoformat(),
        "totalReturnPct": round((values[-1] / values[0] - 1.0) * 100.0, 2),
        "high": round(max(values), 2),
        "low": round(min(values), 2),
        "days": curve,
    }


def daily_pnl_history(num_days: int = 30) -> Dict[str, Any]:
    """
    Purpose: Daily P&L breakdown for the last N trading days, in currency and percent.
    Important: cumulative P&L uses the anchored curve so it reconciles to the live account.
    """
    days, _, curve = _equity_series(num_days)
    rows: List[Dict[str, Any]] = []
    prev = curve[0]["value"]
    cumulative = 0.0
    for c in curve:
        pnl = c["value"] - prev
        cumulative += pnl
        rows.append({
            "date": c["date"], "value": c["value"], "pnl": round(pnl, 2),
            "pnlPct": round(c["dailyReturnPct"], 3), "cumulativePnl": round(cumulative, 2),
        })
        prev = c["value"]
    positive = sum(1 for r in rows if r["pnl"] > 0)
    return {
        "days": rows,
        "totalPnl": round(cumulative, 2),
        "avgDailyPnl": round(cumulative / num_days, 2) if num_days else 0.0,
        "positiveDays": positive,
        "negativeDays": num_days - positive,
        "winRatePct": round(positive / num_days * 100.0, 1) if num_days else 0.0,
    }


def drawdown_analysis() -> Dict[str, Any]:
    """
    Purpose: Track peak-to-trough drawdowns of the equity curve: max drawdown, current
    drawdown and the recovery/underwater state of the account.
    Important: current drawdown is measured from the running high as of the last curve point.
    """
    curve = _equity_series(90)[2]
    peak = float("-inf")
    peak_date = None
    max_dd = 0.0
    max_dd_date = None
    max_dd_peak = None
    underwater = 0
    longest_under = 0
    recovered_date = None

    for c in curve:
        value = c["value"]
        if value >= peak:
            if underwater > 0:
                recovered_date = c["date"]
            peak = value
            peak_date = c["date"]
            underwater = 0
        else:
            underwater += 1
            longest_under = max(longest_under, underwater)
            dd = (peak - value) / peak
            if dd > max_dd:
                max_dd = dd
                max_dd_date = c["date"]
                max_dd_peak = peak_date
    current_dd = (peak - curve[-1]["value"]) / peak if peak > 0 else 0.0
    return {
        "maxDrawdownPct": round(max_dd * 100.0, 2),
        "maxDrawdownDate": max_dd_date,
        "peakBeforeMaxDrawdown": max_dd_peak,
        "currentDrawdownPct": round(current_dd * 100.0, 2),
        "currentPeakDate": peak_date,
        "longestDrawdownDays": longest_under,
        "status": "AT_ALL_TIME_HIGH" if current_dd <= 1e-9 else "UNDERWATER",
        "recoveredDate": recovered_date if current_dd <= 1e-9 else None,
    }


def performance_metrics() -> Dict[str, Any]:
    """
    Purpose: Return/risk statistics over one trading year: annualized return, volatility,
    Sharpe, Sortino, max drawdown and Calmar ratios.
    Important: Sharpe/Sortino use 252-trading-day annualization with a zero risk-free rate.
    """
    days, rets, curve = _equity_series(_TRADING_YEAR)
    n = len(rets)
    start, end = curve[0]["value"], curve[-1]["value"]
    annual = (end / start) ** (_TRADING_YEAR / n) - 1.0 if n else 0.0
    mean = sum(rets) / n
    var = sum((r - mean) ** 2 for r in rets) / (n - 1) if n > 1 else 0.0
    std = math.sqrt(var)
    downside = math.sqrt(sum(min(r, 0.0) ** 2 for r in rets) / (n - 1)) if n > 1 else 0.0
    sharpe = (mean / std) * math.sqrt(_TRADING_YEAR) if std > 0 else 0.0
    sortino = (mean / downside) * math.sqrt(_TRADING_YEAR) if downside > 0 else 0.0
    max_dd = abs(drawdown_analysis()["maxDrawdownPct"]) / 100.0
    calmar = annual / max_dd if max_dd > 0 else 0.0
    win_rate = sum(1 for r in rets if r > 0) / n if n else 0.0
    return {
        "startDate": days[0].isoformat(),
        "endDate": days[-1].isoformat(),
        "startValue": round(start, 2),
        "endValue": round(end, 2),
        "totalReturnPct": round((end / start - 1.0) * 100.0, 2),
        "annualizedReturnPct": round(annual * 100.0, 2),
        "annualizedVolatilityPct": round(std * math.sqrt(_TRADING_YEAR) * 100.0, 2),
        "sharpeRatio": round(sharpe, 2),
        "sortinoRatio": round(sortino, 2),
        "maxDrawdownPct": round(max_dd * 100.0, 2),
        "calmarRatio": round(calmar, 2),
        "bestDayPct": round(max(rets) * 100.0, 2),
        "worstDayPct": round(min(rets) * 100.0, 2),
        "winRatePct": round(win_rate * 100.0, 1),
    }


def monthly_returns() -> Dict[str, Any]:
    """
    Purpose: Monthly return table (calendar month -> return %) built by compounding the daily
    returns of the last two trading years, plus the current year-to-date figure.
    Important: month keys use YYYY-MM so the frontend can render a calendar heat strip.
    """
    days, rets, _ = _equity_series(_TRADING_YEAR * 2)
    factors: Dict[str, float] = {}
    year = datetime.now(timezone.utc).year
    ytd = 1.0
    for d, r in zip(days, rets):
        key = d.strftime("%Y-%m")
        factors[key] = factors.get(key, 1.0) * (1.0 + r)
        if d.year == year:
            ytd *= (1.0 + r)
    rows = {k: round((v - 1.0) * 100.0, 2) for k, v in factors.items()}
    best = max(rows.items(), key=lambda kv: kv[1])
    worst = min(rows.items(), key=lambda kv: kv[1])
    return {
        "months": rows,
        "bestMonth": {"month": best[0], "returnPct": best[1]},
        "worstMonth": {"month": worst[0], "returnPct": worst[1]},
        "averageMonthlyReturn": round(sum(rows.values()) / len(rows), 2),
        "yearToDate": round((ytd - 1.0) * 100.0, 2),
    }