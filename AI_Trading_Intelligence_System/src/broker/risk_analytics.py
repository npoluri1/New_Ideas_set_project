"""
Portfolio risk analytics: VaR, expected shortfall, beta, stress and concentration (IBKR RiskLab style).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/risk_analytics.py
# Purpose: Quantify the paper portfolio's risk from the holdings state: parametric Value at Risk,
# expected shortfall, weighted beta, predefined stress scenarios with estimated impact, and
# concentration / Herfindahl breakdown, plus a combined one-stop risk report.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
from datetime import datetime, timezone
from typing import Any, Dict, List, Tuple

from src.broker import futures as futures_mod, margin, universe
from src.broker.engine import BROKER, depth, quote
from src.broker.hashutil import hash32

# Stress scenarios: shocks keyed by asset class (types) or sector, with a fallback for the rest.
_STRESS_SCENARIOS = [
    {
        "id": "market_crash_20", "name": "Global Market Crash", "severity": "SEVERE",
        "description": "Equities sell off ~20% in a sudden de-risking; crypto and commodities follow.",
        "types": [["stock", -0.20], ["etf", -0.20], ["index", -0.20], ["crypto", -0.28], ["commodity", -0.12], ["forex", -0.04]],
        "default": -0.08,
    },
    {
        "id": "sector_rotation", "name": "Sector Rotation", "severity": "MODERATE",
        "description": "Money rotates out of growth into value: tech and cyclicals fall while banks and energy gain.",
        "sectors": [["Technology", -0.12], ["Consumer Cyclical", -0.08], ["Financials", 0.06], ["Energy", 0.04], ["Telecom", 0.01]],
        "default": -0.02,
    },
    {
        "id": "vol_spike", "name": "Implied Volatility Spike", "severity": "MODERATE",
        "description": "VIX doubles and risk premia reprice; market makers widen spreads and margins rise.",
        "types": [["stock", -0.08], ["etf", -0.06], ["index", -0.08], ["crypto", -0.16], ["commodity", -0.05]],
        "default": -0.05,
    },
    {
        "id": "rate_hike", "name": "Interest Rate Hike", "severity": "MODERATE",
        "description": "Central bank surprises with a 50bp hike; rate-sensitive growth names sell off, commodities firm.",
        "sectors": [["Financials", -0.05], ["Technology", -0.04], ["Energy", 0.03], ["Materials", 0.02]],
        "default": -0.02,
    },
]


# Purpose: Approximate erf inverse (Abramowitz-Stegun) so normal quantiles work without scipy.
def _erf_inv(x: float) -> float:
    if x >= 1.0:
        return math.inf
    if x <= -1.0:
        return -math.inf
    if x == 0.0:
        return 0.0
    a = 0.147
    ln = math.log(1.0 - x * x)
    t = 2.0 / (math.pi * a) + ln / 2.0
    y = math.sqrt(t * t - ln / a)
    return math.copysign(1.0, x) * math.sqrt(y - t)


def _norm_ppf(p: float) -> float:
    """Standard-normal inverse CDF for a probability in (0,1)."""
    return math.sqrt(2.0) * _erf_inv(2.0 * p - 1.0)


def _norm_pdf(z: float) -> float:
    return math.exp(-z * z / 2.0) / math.sqrt(2.0 * math.pi)


# Purpose: Flatten holdings + open positions into USD-valued risk rows with deterministic
# per-asset volatility (hash base + bid-ask spread widening) and universe betas/sectors.
def _portfolio_rows() -> Tuple[List[Dict[str, Any]], float]:
    rows: List[Dict[str, Any]] = []
    total = 0.0
    for sym, h in BROKER.holdings.items():
        try:
            q = quote(sym)
            inst = universe.instrument(sym)
        except KeyError:
            continue
        fx = margin.fx_to_usd(h["currency"])
        value = h["qty"] * q["last"] * fx
        spread_ct = depth(sym)["spread"] / q["last"] if q["last"] else 0.0
        sigma = 0.008 + (hash32(f"vol:{sym}") % 350) / 10000.0 + 0.5 * min(spread_ct, 0.02)
        total += value
        rows.append({
            "symbol": sym, "name": inst["name"], "qty": h["qty"], "last": q["last"],
            "currency": inst["currency"], "fx": fx, "value": value,
            "beta": inst["beta"], "sector": inst["sector"], "region": inst["region"],
            "assetClass": inst["type"], "sigma": round(sigma, 4),
        })
    for pos in BROKER.positions.values():
        try:
            q = quote(pos["symbol"])
            inst = universe.instrument(pos["symbol"])
        except KeyError:
            continue
        fx = pos.get("fx", margin.fx_to_usd(pos.get("currency", "USD")))
        value = pos["qty"] * pos.get("last", q["last"]) * fx
        sigma = 0.008 + (hash32(f"vol:{pos['symbol']}") % 350) / 10000.0
        total += value
        rows.append({
            "symbol": pos["symbol"], "name": inst["name"], "qty": pos["qty"], "last": pos.get("last", q["last"]),
            "currency": inst["currency"], "fx": fx, "value": value, "beta": inst["beta"],
            "sector": inst["sector"], "region": inst["region"], "assetClass": inst["type"],
            "sigma": round(sigma, 4),
        })
    for r in rows:
        r["weight"] = r["value"] / total if total else 0.0
    return rows, total


def _portfolio_vol(rows: List[Dict[str, Any]]) -> float:
    """Daily portfolio volatility assuming independent assets (diagonal covariance)."""
    return math.sqrt(sum((r["weight"] * r["sigma"]) ** 2 for r in rows))


def portfolio_var(confidence: float = 0.95, horizon_days: int = 1) -> Dict[str, Any]:
    """
    Purpose: Parametric Value at Risk over the risky book using the normal distribution.
    Important: deterministic — volatility is hash-seeded per symbol and scaled by the bid-ask
    spread; correlations are assumed zero so the result is conservative-to-neutral for longs.
    """
    rows, total = _portfolio_rows()
    daily_vol = _portfolio_vol(rows)
    horizon_vol = daily_vol * math.sqrt(max(1, horizon_days))
    z = _norm_ppf(confidence)
    var_amount = z * horizon_vol * total
    var_pct = z * horizon_vol * 100.0
    sq = [(r["weight"] * r["sigma"]) ** 2 for r in rows]
    denom = sum(sq) or 1.0
    top = sorted(
        [{"symbol": r["symbol"], "valuePct": round(r["weight"] * 100.0, 2), "contributionPct": round(s ** 2 / denom * 100.0, 2)} for r, s in zip(rows, sq)],
        key=lambda c: -c["contributionPct"],
    )[:5]
    return {
        "confidence": confidence,
        "horizonDays": horizon_days,
        "model": "parametric_normal",
        "portfolioValue": round(total, 2),
        "nHoldings": len(rows),
        "dailyVolPct": round(daily_vol * 100.0, 2),
        "horizonVolPct": round(horizon_vol * 100.0, 2),
        "varPct": round(var_pct, 2),
        "varAmount": round(var_amount, 2),
        "zScore": round(z, 2),
        "topContributors": top,
    }


def expected_shortfall(confidence: float = 0.95) -> Dict[str, Any]:
    """
    Purpose: Conditional Value at Risk (tail loss beyond the VaR threshold) for the risky book.
    Important: for the normal distribution CVaR = sigma * phi(z) / (1 - confidence) per unit value.
    """
    rows, total = _portfolio_rows()
    daily_vol = _portfolio_vol(rows)
    z = _norm_ppf(confidence)
    factor = _norm_pdf(z) / max(1e-9, 1.0 - confidence)
    cvar_pct = daily_vol * factor * 100.0
    var_pct = z * daily_vol * 100.0
    return {
        "confidence": confidence,
        "model": "parametric_normal",
        "portfolioValue": round(total, 2),
        "expectedShortfallPct": round(cvar_pct, 2),
        "expectedShortfallAmount": round(cvar_pct / 100.0 * total, 2),
        "varPct": round(var_pct, 2),
        "ratioToVar": round(cvar_pct / var_pct, 2) if var_pct else None,
    }


def portfolio_beta() -> Dict[str, Any]:
    """
    Purpose: Weighted market beta of the portfolio (value-weighted average over holdings).
    Important: betas come from the universe fundamentals and are stable per symbol.
    """
    rows, total = _portfolio_rows()
    beta = sum(r["weight"] * r["beta"] for r in rows) if total else 0.0
    return {"beta": round(beta, 3), "marketProxy": "S&P 500 / NIFTY composite", "nHoldings": len(rows)}


def stress_test() -> Dict[str, Any]:
    """
    Purpose: Estimated portfolio impact under the pre-defined stress scenarios (crash, rotation,
    vol spike, rate hike), applied to holdings' asset classes and sectors.
    Important: impacts are deterministic and expressed in USD and % of the risky book; a hedge
    hint names the index/commodity futures contract that best offsets the shock.
    """
    rows, total = _portfolio_rows()
    scenarios: List[Dict[str, Any]] = []
    for scenario in _STRESS_SCENARIOS:
        impact = 0.0
        worst = None
        worst_abs = -1.0
        for r in rows:
            shock = None
            for asset_class, sh in scenario.get("types", []):
                if r["assetClass"] == asset_class:
                    shock = sh
                    break
            if shock is None:
                for sector, sh in scenario.get("sectors", []):
                    if r["sector"] == sector:
                        shock = sh
                        break
            if shock is None:
                shock = scenario["default"]
            row_impact = r["value"] * shock
            impact += row_impact
            if abs(row_impact) > worst_abs:
                worst_abs = abs(row_impact)
                worst = r["symbol"]
        scenarios.append({
            "id": scenario["id"],
            "name": scenario["name"],
            "severity": scenario["severity"],
            "description": scenario["description"],
            "impactUsd": round(impact, 2),
            "impactPct": round(impact / total * 100.0, 2) if total else 0.0,
            "worstHit": worst,
            "hedgeHint": _hedge_hint(rows, scenario["id"]),
        })
    return {"totalValue": round(total, 2), "scenarios": scenarios}


def _hedge_hint(rows: List[Dict[str, Any]], scenario_id: str) -> str:
    """Suggest a short futures hedge (index or commodity) from the available contract book."""
    region = "apac" if any(r["region"] == "apac" for r in rows) else ("emea" if any(r["region"] == "emea" for r in rows) else "americas")
    has_commodity = any(r["assetClass"] == "commodity" for r in rows)
    roots = {c["root"] for c in futures_mod.contacts()}
    if scenario_id == "market_crash_20" and "ES" in roots and region != "apac":
        return "Short ES (S&P 500) futures to hedge broad index beta."
    if scenario_id == "market_crash_20" and "NIFTY" in roots:
        return "Short NIFTY futures to hedge broad index beta."
    if scenario_id in ("vol_spike", "rate_hike") and region == "apac" and "NIFTY" in roots:
        return "Consider NIFTY index puts or short NIFTY futures for downside protection."
    if has_commodity and ("GC" in roots or "CL" in roots):
        return "Hedge commodity exposure with short CL or GC futures."
    return "No liquid futures hedge found for this scenario; prefer cash raise and stop-losses."


def concentration_risk() -> Dict[str, Any]:
    """
    Purpose: Portfolio concentration broken down by asset class, region and sector, with
    Herfindahl-Hirschman indices (sum of squared weights) and a crowding classification.
    Important: HHI above 0.25 is flagged HIGH; the breakdown uses the risky-book value weights.
    """
    rows, total = _portfolio_rows()

    def bucketize(key: str) -> Dict[str, Dict[str, Any]]:
        buckets: Dict[str, float] = {}
        for r in rows:
            buckets[r[key]] = buckets.get(r[key], 0.0) + r["value"]
        return {
            k: {"usd": round(v, 2), "weight": round(v / total * 100.0, 2) if total else 0.0}
            for k, v in sorted(buckets.items(), key=lambda kv: -kv[1])
        }

    def hhi(buckets: Dict[str, Dict[str, Any]]) -> float:
        return round(sum((b["weight"] / 100.0) ** 2 for b in buckets.values()), 4)

    by_class = bucketize("assetClass")
    by_region = bucketize("region")
    by_sector = bucketize("sector")
    overall = round(sum((r["weight"]) ** 2 for r in rows), 4)
    designation = "LOW" if overall < 0.15 else ("MODERATE" if overall < 0.25 else "HIGH")
    top = max(rows, key=lambda r: r["weight"]) if rows else None
    return {
        "assetClass": by_class,
        "region": by_region,
        "sector": by_sector,
        "herfindahl": {
            "overall": overall,
            "assetClass": hhi(by_class),
            "region": hhi(by_region),
            "sector": hhi(by_sector),
        },
        "classification": designation,
        "topHolding": top["symbol"] if top else None,
        "maxWeightPct": round(top["weight"] * 100.0, 2) if top else 0.0,
    }


def risk_report() -> Dict[str, Any]:
    """
    Purpose: Combined one-stop risk report joining VaR, expected shortfall, beta, stress and
    concentration, with a simple weighted risk score for the dashboard ribbon.
    Important: fully deterministic given the account state and universe data.
    """
    var = portfolio_var()
    es = expected_shortfall()
    beta = portfolio_beta()
    stress = stress_test()
    conc = concentration_risk()
    worst_stress = min(s["impactPct"] for s in stress["scenarios"]) or 0.0
    hhi_penalty = {"LOW": 5.0, "MODERATE": 12.0, "HIGH": 22.0}[conc["classification"]]
    risk_score = max(0.0, min(100.0, 20.0 + var["varPct"] * 18.0 + abs(beta["beta"]) * 8.0 + hhi_penalty + abs(worst_stress) * 2.0))
    return {
        "generatedAt": datetime.now(timezone.utc).isoformat(),
        "var": var,
        "expectedShortfall": es,
        "beta": beta,
        "stress": stress,
        "concentration": conc,
        "riskScore": round(risk_score, 1),
        "riskBand": "LOW" if risk_score < 40 else ("MODERATE" if risk_score < 65 else "HIGH"),
    }