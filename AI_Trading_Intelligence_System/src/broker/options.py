"""
Options chain engine with Greeks (moomoo / Kite / IBKR).
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/options.py
# Purpose: Generate a full option chain for a stock/futures symbol — strike ladder, bid/ask,
# implied vol and Greek surface (delta/gamma/theta/vega) plus moneyness — for the options page.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, List

from src.broker import engine, universe
from src.broker.hashutil import hash32


def _expiry_dates(count: int = 2) -> List[str]:
    today = datetime.now(timezone.utc).date()
    return [(today + timedelta(days=14 + i * 28)).isoformat() for i in range(count)]


# Purpose: Black-Scholes-style approximation of option premiums, IV and the Greeks needed
# by Kite/moomoo so the paper chain looks credible. All inputs are deterministic.
def _greeks(S: float, K: float, T: float, r: float, sigma: float) -> Dict[str, float]:
    if T <= 0.0 or sigma <= 0.0:
        return {"premium": 0.0, "delta": 0.5 if S >= K else -0.5, "gamma": 0.0, "theta": 0.0, "vega": 0.0}
    d1 = (math.log(S / K) + (r + 0.5 * sigma * sigma) * T) / (sigma * math.sqrt(T))
    d2 = d1 - sigma * math.sqrt(T)
    import math as _m

    def N(x: float) -> float:
        return 0.5 * (1.0 + _m.erf(x / _m.sqrt(2.0)))
    call = S * N(d1) - K * math.exp(-r * T) * N(d2)
    put = K * math.exp(-r * T) * N(-d2) - S * N(-d1)
    delta_c = N(d1)
    gamma = math.exp(-0.5 * d1 * d1) / (S * sigma * math.sqrt(2 * math.pi * T))
    vega = S * math.exp(-0.5 * d1 * d1) * math.sqrt(T) / math.sqrt(2 * math.pi)
    theta_c = -(S * math.exp(-0.5 * d1 * d1) * sigma) / (2 * math.sqrt(2 * math.pi * T)) - r * K * math.exp(-r * T) * N(d2)
    return {
        "premium": call, "delta": delta_c, "gamma": gamma, "theta": theta_c, "vega": vega / 100.0,
        "currency": "USD",
    }


# Purpose: Build the full chain for a symbol. The underlying price comes from the quote
# engine; strikes step around it using the instrument tick/currency conventions.
def chain(symbol: str, contracts: int = 9) -> Dict[str, Any]:
    inst = universe.instrument(symbol)
    q = engine.quote(symbol)
    S = q["last"]
    step = _strike_step(inst["base"])
    # Build the strike ladder on the exchange step grid around the spot, then dedupe:
    # round(max(s, step), 0) used banker's rounding, which collapsed distinct strikes to the
    # same integer for any symbol whose base isn't a multiple of the step (e.g. NVDA@178.67
    # step 5 -> 170.37/175.37/180.37 all rounded to 180.0), producing degenerate strategy P&L.
    half = (contracts // 2) * step
    lo = math.floor((S - half) / step) * step
    strikes = []
    for i in range(contracts):
        k = round(lo + i * step, 2)
        if k < step:
            k = step
        if k not in strikes:
            strikes.append(k)
    # Top up if floor-clamping removed entries so the chain stays full-sized.
    while len(strikes) < contracts:
        nxt = round(strikes[-1] + step, 2)
        if nxt in strikes:
            nxt = round(strikes[-1] + step * 2, 2)
        strikes.append(nxt)

    expiries = _expiry_dates()
    atm_idx = (contracts - 1) // 2
    atm_iv = 0.26 + (hash32(symbol) % 40) / 1000.0
    rows: List[Dict[str, Any]] = []
    for i, K in enumerate(strikes):
        moneyness = "OTM" if S < K else ("ITM" if S > K * 1.01 else "ATM")
        # IV smile: farther strikes get slightly wider IVs.
        iv = atm_iv + abs(i - atm_idx) * 0.015
        T = 14.0 / 365.0
        c = _greeks(S, K, T, 0.04, iv)
        p = _greeks(S, K, T, 0.04, iv)
        call_prem = max(c["premium"], 0.05)
        put_prem = max(abs(S - K) + call_prem - S * 0.02, 0.05)
        rows.append({
            "strike": K,
            "expiry": expiries[0],
            "moneyness": moneyness,
            "call": {
                "bid": round(max(call_prem - 0.15, 0.01), 2),
                "ask": round(call_prem + 0.15, 2),
                "last": round(call_prem, 2),
                "iv": round(iv * 100, 1),
                "delta": round(c["delta"], 3),
                "gamma": round(c["gamma"], 5),
                "theta": round(c["theta"] * 10, 3),
                "vega": round(c["vega"], 4),
                "oi": int(1000 + (hash32(f"{symbol}:C:{K}") % 90000)),
                "volume": int(100 + (hash32(f"{symbol}:CV:{K}") % 12000)),
            },
            "put": {
                "bid": round(max(put_prem - 0.15, 0.01), 2),
                "ask": round(put_prem + 0.15, 2),
                "last": round(put_prem, 2),
                "iv": round(iv * 100, 1),
                "delta": round(-c["delta"] * 0.97, 3),
                "gamma": round(c["gamma"], 5),
                "theta": round(c["theta"] * 0.9 * 10, 3),
                "vega": round(c["vega"], 4),
                "oi": int(1000 + (hash32(f"{symbol}:P:{K}") % 90000)),
                "volume": int(100 + (hash32(f"{symbol}:PV:{K}") % 12000)),
            },
        })

    return {
        "symbol": symbol,
        "name": inst["name"],
        "underlying": S,
        "currency": inst["currency"],
        "expiries": expiries,
        "contracts": rows,
    }


def _strike_step(base: float) -> float:
    """
    Strike spacing scaled to the price so a 9-strike ladder brackets the spot properly:
    pick the smallest nice unit (0.5..100) whose count across the price stays within 50
    (e.g. NVDA ~150 -> 5, AAPL ~200 -> 5, RELIANCE ~3400 -> 100, DBS ~37 -> 1).
    Important: the old "largest unit <= base" rule returned step=100 for NVDA, which
    collapsed most of the ladder onto the floor clamp and made strategy legs degenerate.
    """
    for unit in (0.5, 1.0, 2.5, 5.0, 10.0, 20.0, 50.0, 100.0):
        if base / unit <= 50.0:
            return unit
    return 100.0


# Purpose: Conventional NSE-style option instrument code, e.g. AFL.14.09.2024.CE for
# the Indian apps, or moomoo's O:AAPL240913C2100 for US.
def nse_code(symbol: str, expiry: str, strike: float, opt_type: str) -> str:
    return f"{symbol}.{expiry.replace('-', '')}.{opt_type.upper()}{int(strike)}"