"""
Options strategy analyzer: multi-leg strategy P&L profiles from the synthetic chain.
"""
# AUTO-DOCUMENTATION: logical comments: src/broker/strategies.py
# Purpose: Price the standard multi-leg options strategies against the chain's mid premiums,
# produce the max profit/loss, breakevens, margin and expiry payoff table, and suggest the
# right strategy for a symbol given market bias and the implied-vol regime.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

from typing import Any, Dict, List, Optional, Tuple

from src.broker import options, screener, universe
from src.broker.engine import BROKER, depth, quote

_STRATEGIES: Dict[str, Dict[str, Any]] = {
    "covered_call": {
        "name": "Covered Call", "bias": "bullish", "risk": "LOW",
        "description": "Long 100 shares with a short OTM call sold against them; collects premium income while capping upside.",
    },
    "protective_put": {
        "name": "Protective Put", "bias": "bearish", "risk": "LOW",
        "description": "Own the stock with a long put as insurance; floors the downside at the cost of the premium.",
    },
    "long_straddle": {
        "name": "Long Straddle", "bias": "volatile", "risk": "HIGH",
        "description": "Long ATM call plus long ATM put; profits from a large move in either direction, expensive to hold.",
    },
    "short_straddle": {
        "name": "Short Straddle", "bias": "neutral", "risk": "VERY HIGH",
        "description": "Short ATM call plus short ATM put; keeps premium if the price stays pinned to the strike, with open tail risk.",
    },
    "bull_call_spread": {
        "name": "Bull Call Spread", "bias": "bullish", "risk": "LOW",
        "description": "Buy a low-strike call and sell a higher-strike call; defined-risk bullish trade on a move upward.",
    },
    "bear_put_spread": {
        "name": "Bear Put Spread", "bias": "bearish", "risk": "LOW",
        "description": "Buy a high-strike put and sell a lower-strike put; defined-risk bearish trade on a move downward.",
    },
    "iron_condor": {
        "name": "Iron Condor", "bias": "neutral", "risk": "MEDIUM",
        "description": "Short OTM call/put with long wings one strike further out; theta income inside a defined risk box.",
    },
    "iron_butterfly": {
        "name": "Iron Butterfly", "bias": "neutral", "risk": "MEDIUM",
        "description": "Short ATM call and put with long wings one strike out; tighter credit than the condor, peaked at the strike.",
    },
}


# Purpose: Resolve a requested strike to the nearest strike the synthetic chain lists.
def _row_for(chain_data: Dict[str, Any], strike: float) -> Dict[str, Any]:
    return min(chain_data["contracts"], key=lambda r: abs(r["strike"] - strike))


# Purpose: Chain mid premium for a call/put leg kind at (nearest) strike K.
def _premium(chain_data: Dict[str, Any], strike: float, kind: str) -> float:
    row = _row_for(chain_data, strike)
    side = "call" if "call" in kind else "put"
    return round((row[side]["bid"] + row[side]["ask"]) / 2.0, 4)


def _leg(kind: str, strike: float, premium: float, entry: Optional[float] = None) -> Dict[str, Any]:
    """Leg descriptor: kind (stock/long/short call/put), strike, premium paid per share."""
    return {"kind": kind, "strike": float(strike), "premium": round(float(premium), 4), "entry": entry}


# Purpose: Intrinsic-value payoff of a single leg per share of the underlying, premium included.
def _leg_payoff(leg: Dict[str, Any], p: float) -> float:
    k = leg["strike"]
    if leg["kind"] == "stock":
        return p - leg.get("entry", k)
    if leg["kind"] == "long_call":
        return max(p - k, 0.0) - leg["premium"]
    if leg["kind"] == "short_call":
        return leg["premium"] - max(p - k, 0.0)
    if leg["kind"] == "long_put":
        return max(k - p, 0.0) - leg["premium"]
    return leg["premium"] - max(k - p, 0.0)  # short_put


def _per_share(legs: List[Dict[str, Any]], p: float) -> float:
    return sum(_leg_payoff(leg, p) for leg in legs)


# Purpose: Wide-window scan of the P&L surface. Losses are bounded by the price floor of 0;
# an upside profit that is still rising at the top of the window is flagged as unlimited.
def _compute_stats(legs: List[Dict[str, Any]], underlying: float) -> Dict[str, Any]:
    strikes = [leg["strike"] for leg in legs if leg["kind"] != "stock"]
    top_mark = max(strikes, default=underlying)
    hi = max(underlying * 1.5, top_mark * 1.5, top_mark + underlying * 0.5)
    lo = 0.0
    steps = 12000
    best = float("-inf")
    worst = float("inf")
    for i in range(steps + 1):
        p = lo + (hi - lo) * i / steps
        v = _per_share(legs, p)
        best = max(best, v)
        worst = min(worst, v)
    # If the curve is still climbing at the window edge the upside is open-ended.
    near_top = _per_share(legs, hi)
    below_top = _per_share(legs, hi - (hi - lo) / steps * 2.0)
    return {"maxProfit": best, "maxLoss": worst, "unlimitedUp": near_top > below_top}


# Purpose: Find per-share breakeven price points by detecting sign changes of the P&L over a
# fine grid, refining each crossing with bisection.
def _breakevens(legs: List[Dict[str, Any]], underlying: float) -> List[float]:
    strikes = [leg["strike"] for leg in legs if leg["kind"] != "stock"]
    hi = max(underlying * 1.5, max(strikes, default=underlying) * 1.5)
    lo = 0.0
    step = (hi - lo) / 6000.0
    prev_p = lo
    prev_v = _per_share(legs, lo)
    points: List[float] = []
    p = lo + step
    while p <= hi + step:
        cur_v = _per_share(legs, p)
        crossed = (prev_v <= 0.0 < cur_v) or (prev_v >= 0.0 > cur_v)
        if crossed:
            a, b, fa = prev_p, p, prev_v
            for _ in range(40):
                m = (a + b) / 2.0
                fm = _per_share(legs, m)
                if (fa <= 0.0 < fm) or (fa >= 0.0 > fm):
                    b = m
                else:
                    a, fa = m, fm
            points.append(round((a + b) / 2.0, 2))
        prev_p, prev_v = p, cur_v
        p += step
    return points


def _pnl_table(legs: List[Dict[str, Any]], underlying: float) -> List[Dict[str, Any]]:
    """Expiry P&L table from 0.75x to 1.25x the underlying, per-share and per-contract."""
    rows: List[Dict[str, Any]] = []
    for i in range(11):
        p = underlying * (0.75 + i * 0.05)
        v = _per_share(legs, p)
        rows.append({"price": round(p, 2), "pnl": round(v * 100.0, 2), "pnlPerShare": round(v, 4)})
    return rows


def _legs_for(strategy_type: str, chain_data: Dict[str, Any], strike1: Optional[float], strike2: Optional[float]) -> List[Dict[str, Any]]:
    """Assemble the leg basket for a strategy from the chain, defaulting strikes to the ATM line."""
    underlying = chain_data["underlying"]
    strikes = [r["strike"] for r in chain_data["contracts"]]
    step = strikes[1] - strikes[0]
    atm = min(strikes, key=lambda k: abs(k - underlying))
    above = min([k for k in strikes if k > underlying], default=max(strikes))
    below = max([k for k in strikes if k < underlying], default=min(strikes))
    k1 = _row_for(chain_data, strike1)["strike"] if strike1 is not None else atm

    stock = _leg("stock", underlying, 0.0, entry=underlying)

    if strategy_type == "covered_call":
        call_k = _row_for(chain_data, strike1)["strike"] if strike1 is not None else above
        return [stock, _leg("short_call", call_k, _premium(chain_data, call_k, "short_call"))]
    if strategy_type == "protective_put":
        put_k = _row_for(chain_data, strike1)["strike"] if strike1 is not None else below
        return [stock, _leg("long_put", put_k, _premium(chain_data, put_k, "long_put"))]
    if strategy_type == "long_straddle":
        return [_leg("long_call", k1, _premium(chain_data, k1, "long_call")), _leg("long_put", k1, _premium(chain_data, k1, "long_put"))]
    if strategy_type == "short_straddle":
        return [_leg("short_call", k1, _premium(chain_data, k1, "short_call")), _leg("short_put", k1, _premium(chain_data, k1, "short_put"))]
    if strategy_type == "bull_call_spread":
        k2 = _row_for(chain_data, strike2)["strike"] if strike2 is not None else (above if k1 < above else k1 + step)
        k2 = max(k1 + step, k2) if k2 <= k1 else k2
        return [_leg("long_call", k1, _premium(chain_data, k1, "long_call")), _leg("short_call", k2, _premium(chain_data, k2, "short_call"))]
    if strategy_type == "bear_put_spread":
        k2 = _row_for(chain_data, strike2)["strike"] if strike2 is not None else (below if k1 > below else k1 - step)
        k2 = min(k1 - step, k2) if k2 >= k1 else k2
        return [_leg("long_put", k1, _premium(chain_data, k1, "long_put")), _leg("short_put", k2, _premium(chain_data, k2, "short_put"))]
    if strategy_type == "iron_condor":
        sc = _row_for(chain_data, strike1)["strike"] if strike1 is not None else above
        sp = _row_for(chain_data, strike2)["strike"] if strike2 is not None else below
        idx_c = strikes.index(sc)
        idx_p = strikes.index(sp)
        lc = strikes[min(idx_c + 1, len(strikes) - 1)]
        lp = strikes[max(idx_p - 1, 0)]
        return [
            _leg("short_call", sc, _premium(chain_data, sc, "short_call")),
            _leg("long_call", lc, _premium(chain_data, lc, "long_call")),
            _leg("short_put", sp, _premium(chain_data, sp, "short_put")),
            _leg("long_put", lp, _premium(chain_data, lp, "long_put")),
        ]
    # iron_butterfly
    return [
        _leg("short_call", k1, _premium(chain_data, k1, "short_call")),
        _leg("short_put", k1, _premium(chain_data, k1, "short_put")),
        _leg("long_call", k1 + step, _premium(chain_data, k1 + step, "long_call")),
        _leg("long_put", k1 - step, _premium(chain_data, k1 - step, "long_put")),
    ]


def _net_credit(legs: List[Dict[str, Any]]) -> float:
    """>= 0 when the strategy collects a net credit, < 0 when it costs a net debit."""
    return sum(leg["premium"] if leg["kind"].startswith("short") else -leg["premium"] for leg in legs)


# Purpose: Margin required for one contract (100 shares). Defined-risk baskets use max loss;
# naked shorts use a simplified 20% SPAN model; stock-backed legs use the stock margin.
def _margin_required(strategy_type: str, underlying: float, legs: List[Dict[str, Any]], max_loss_per_share: float) -> float:
    if strategy_type in ("iron_condor", "iron_butterfly", "bull_call_spread", "bear_put_spread"):
        return round(abs(max_loss_per_share) * 100.0, 2)
    if strategy_type == "long_straddle":
        cost = sum(leg["premium"] for leg in legs if leg["kind"].startswith("long"))
        return round(cost * 100.0, 2)
    if strategy_type == "protective_put":
        return round(underlying * 100.0, 2)
    if strategy_type == "short_straddle":
        return round(0.20 * underlying * 100.0, 2)
    return round(0.20 * underlying * 100.0, 2)  # covered_call stock margin


def analyze_strategy(strategy_type: str, symbol: str, strike1: Optional[float] = None,
                     strike2: Optional[float] = None, expiry: Optional[str] = None) -> Dict[str, Any]:
    """
    Purpose: Full P&L profile of a standard options strategy built from the synthetic chain.
    Important: premiums are the chain mids (1 contract = 100 underlying); payoffs are intrinsic
    at expiry, so the profile is deterministic for a given symbol and strike selection.
    """
    if strategy_type not in _STRATEGIES:
        raise ValueError(f"Unknown strategy '{strategy_type}'. See available_strategies().")
    chain_data = options.chain(symbol)
    underlying = chain_data["underlying"]
    legs = _legs_for(strategy_type, chain_data, strike1, strike2)
    stats = _compute_stats(legs, underlying)
    max_profit = None if stats["unlimitedUp"] else round(stats["maxProfit"] * 100.0, 2)
    max_loss = round(abs(stats["maxLoss"]) * 100.0, 2)
    breakevens = _breakevens(legs, underlying)
    margin_required = _margin_required(strategy_type, underlying, legs, stats["maxLoss"])
    rr = None if max_profit is None or max_loss <= 0 else round(max_profit / max_loss, 2)
    leg_rows = [
        {"side": "STOCK" if leg["kind"] == "stock" else ("SELL" if leg["kind"].startswith("short") else "BUY"),
         "option": ("STOCK" if leg["kind"] == "stock" else leg["kind"].split("_")[1].upper()),
         "strike": leg["strike"], "premiumPerShare": leg["premium"],
         "notionalPerContract": round(leg["premium"] * 100.0, 2) if leg["kind"] != "stock" else round(underlying * 100.0, 2)}
        for leg in legs
    ]
    meta = _STRATEGIES[strategy_type]
    depth_row = depth(symbol)
    return {
        "strategy": strategy_type,
        "name": meta["name"],
        "risk": meta["risk"],
        "symbol": symbol,
        "underlyingName": universe.instrument(symbol)["name"],
        "underlying": underlying,
        "currency": chain_data["currency"],
        "expiry": expiry or chain_data["expiries"][0],
        "contracts": 1,
        "lotSize": 100,
        "description": f"{meta['description']} ATM IV {_row_for(chain_data, underlying)['call']['iv']}%.",
        "maxProfit": max_profit,
        "maxProfitUnlimited": bool(stats["unlimitedUp"]),
        "maxLoss": max_loss,
        "breakevenPoints": breakevens,
        "marginRequired": margin_required,
        "netPremium": round(_net_credit(legs) * 100.0, 2),
        "riskRewardRatio": rr,
        "legs": leg_rows,
        "pnlAtExpiry": _pnl_table(legs, underlying),
        "liquidity": {"bidTotal": depth_row["bidTotal"], "askTotal": depth_row["askTotal"]},
        "status": "SIMULATED",
    }


def available_strategies() -> Dict[str, Any]:
    """
    Purpose: Catalog of the supported multi-leg strategies for pickers, help screens and
    strategy-suggestion drop-downs.
    """
    return {"count": len(_STRATEGIES), "strategies": [{"id": k, **v} for k, v in _STRATEGIES.items()]}


def _screener_row(symbol: str) -> Optional[Dict[str, Any]]:
    """Live screener row (quote + fundamentals) for a symbol, or None when unknown."""
    try:
        return next((r for r in screener.run({})["rows"] if r["symbol"] == symbol), None)
    except KeyError:
        return None


def strategy_suggest(symbol: str, bias: str = "neutral") -> Dict[str, Any]:
    """
    Purpose: Recommend strategies for a symbol given market bias and the chain's implied-vol
    level, ranked with confidence scores and the actual strikes the analyzer would use.
    Important: IV regime comes from the ATM chain belly; momentum from the screener rows;
    only universe-listed (optionable) symbols are supported.
    """
    valid_biases = {"bullish", "bearish", "neutral", "volatile"}
    if bias not in valid_biases:
        raise ValueError(f"bias must be one of {sorted(valid_biases)}")
    chain_data = options.chain(symbol)
    underlying = chain_data["underlying"]
    atm = _row_for(chain_data, underlying)
    iv = atm["call"]["iv"]
    iv_level = "LOW" if iv < 35 else ("HIGH" if iv > 50 else "NORMAL")
    srow = _screener_row(symbol)
    momentum = srow["changePct"] if srow else 0.0
    rsi = srow.get("rsi") if srow else None
    watched = symbol in {s for watchlist in BROKER.watchlists.values() for s in watchlist}

    def baseline(item: str, credit_play: bool) -> int:
        conf = 70
        if iv_level == "HIGH":
            conf += 12 if credit_play else -10
        elif iv_level == "LOW":
            conf += 10 if not credit_play else -12
        if item in ("bull_call_spread", "bear_put_spread") and abs(momentum) > 1.0:
            conf += 6
        if watched:
            conf += 4
        return max(40, min(96, conf))

    candidates: List[Tuple[str, bool, int]] = []
    if bias == "bullish":
        candidates = [
            ("bull_call_spread", False, 8),
            ("covered_call", True, 0),
        ] + ([("protective_put", True, 4)] if rsi is not None and rsi < 40 else [])
    elif bias == "bearish":
        candidates = [
            ("protective_put", True, 8),
            ("bear_put_spread", False, 6),
        ]
    elif bias == "volatile":
        candidates = [
            ("long_straddle", False, 12),
            ("bull_call_spread", False, 0),
            ("protective_put", True, 0),
        ]
    else:  # neutral
        candidates = [
            ("iron_condor", True, 10),
            ("short_straddle", True, 4),
            ("covered_call", True, 0),
        ]

    iv_rationale = ("premiums are cheap, buying makes sense" if iv_level == "LOW"
                    else ("premiums are rich, selling makes sense" if iv_level == "HIGH" else "premiums are fairly priced"))
    suggestions: List[Dict[str, Any]] = []
    for item, credit_play, boost in candidates:
        profile = analyze_strategy(item, symbol)
        conf = baseline(item, credit_play) + boost
        reasons = [f"ATM IV {iv}% ({iv_level}) — {iv_rationale}.",
                   f"Momentum {momentum:+.2f}% today." if srow else "No live momentum row.",
                   "Symbol is on your watchlist." if watched else None]
        suggestions.append({
            "strategy": item,
            "name": profile["name"],
            "risk": profile["risk"],
            "description": profile["description"],
            "confidence": conf,
            "reason": " ".join(r for r in reasons if r),
            "strike1": next((lg["strike"] for lg in profile["legs"] if lg["option"] in ("CALL", "PUT") and lg["side"] == "BUY"), None),
            "strike2": next((lg["strike"] for lg in profile["legs"] if lg["option"] in ("CALL", "PUT") and lg["side"] == "SELL"), None),
            "maxProfit": profile["maxProfit"],
            "maxLoss": profile["maxLoss"],
            "marginRequired": profile["marginRequired"],
            "riskRewardRatio": profile["riskRewardRatio"],
        })
    return {
        "symbol": symbol,
        "name": universe.instrument(symbol)["name"],
        "bias": bias,
        "underlying": underlying,
        "atmIv": iv,
        "ivLevel": iv_level,
        "lastPrice": quote(symbol)["last"],
        "suggestions": suggestions,
    }