"""
Options Pricing & Greeks — Black-Scholes pricing, Greeks calculation, options chain.
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/options_pricing.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import math
import uuid
import random
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass, field
from enum import Enum


# Purpose: Define the class `OptionType` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OptionType(Enum):
    CALL = "call"
    PUT = "put"


# Purpose: Define the class `OptionGreeks` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class OptionGreeks:
    delta: float = 0.0
    gamma: float = 0.0
    theta: float = 0.0
    vega: float = 0.0
    rho: float = 0.0
    implied_volatility: float = 0.0

    def to_dict(self) -> Dict[str, float]:
        return {
            "delta": round(self.delta, 4),
            "gamma": round(self.gamma, 4),
            "theta": round(self.theta, 4),
            "vega": round(self.vega, 4),
            "rho": round(self.rho, 4),
            "implied_volatility": round(self.implied_volatility, 4),
        }


# Purpose: Define the class `OptionContract` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class OptionContract:
    symbol: str = ""
    underlying: str = ""
    expiration: datetime = field(default_factory=datetime.now)
    strike: float = 0.0
    option_type: OptionType = OptionType.CALL
    bid: float = 0.0
    ask: float = 0.0
    last: float = 0.0
    volume: int = 0
    open_interest: int = 0
    iv: float = 0.0
    greeks: OptionGreeks = field(default_factory=OptionGreeks)

    @property
    def mid(self) -> float:
        return (self.bid + self.ask) / 2 if self.bid and self.ask else self.last

    @property
    def spread(self) -> float:
        return self.ask - self.bid if self.ask and self.bid else 0.0

    @property
    def days_to_expiration(self) -> int:
        return max((self.expiration - datetime.now()).days, 0)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "symbol": self.symbol,
            "underlying": self.underlying,
            "expiration": self.expiration.isoformat(),
            "strike": self.strike,
            "option_type": self.option_type.value,
            "bid": round(self.bid, 2),
            "ask": round(self.ask, 2),
            "last": round(self.last, 2),
            "mid": round(self.mid, 2),
            "spread": round(self.spread, 2),
            "volume": self.volume,
            "open_interest": self.open_interest,
            "iv": round(self.iv, 4),
            "days_to_expiration": self.days_to_expiration,
            "greeks": self.greeks.to_dict(),
        }


# Purpose: Define the class `OptionChain` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class OptionChain:
    underlying: str = ""
    underlying_price: float = 0.0
    expiration_dates: List[datetime] = field(default_factory=list)
    chains: Dict[str, Dict[str, List[OptionContract]]] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        serializable_chains = {}
        for exp_str, chain_data in self.chains.items():
            serializable_chains[exp_str] = {
                "calls": [c.to_dict() for c in chain_data.get("calls", [])],
                "puts": [c.to_dict() for c in chain_data.get("puts", [])],
            }
        return {
            "underlying": self.underlying,
            "underlying_price": self.underlying_price,
            "expiration_dates": [d.isoformat() for d in self.expiration_dates],
            "chains": serializable_chains,
        }


# Purpose: Define the class `OptionsEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OptionsEngine:
    def __init__(self, risk_free_rate: float = 0.05):
        self._risk_free_rate = risk_free_rate
        self._option_counter = 0

    @staticmethod
    def _normal_cdf(x: float) -> float:
        a1 = 0.254829592
        a2 = -0.284496736
        a3 = 1.421413741
        a4 = -1.453152027
        a5 = 1.061405429
        p = 0.3275911
        sign = 1.0
        if x < 0:
            sign = -1.0
            x = -x
        t = 1.0 / (1.0 + p * x)
        y = 1.0 - (((((a5 * t + a4) * t) + a3) * t + a2) * t + a1) * t * math.exp(-x * x / 2.0)
        return 0.5 * (1.0 + sign * y)

    @staticmethod
    def _normal_pdf(x: float) -> float:
        return math.exp(-0.5 * x * x) / math.sqrt(2.0 * math.pi)

    @staticmethod
    def _days_to_years(days: float) -> float:
        return days / 365.0

    def black_scholes_price(
        self, S: float, K: float, T: float, r: float, sigma: float, option_type: str
    ) -> float:
        if T <= 0:
            if option_type == "call":
                return max(S - K, 0.0)
            else:
                return max(K - S, 0.0)
        if sigma <= 0 or S <= 0 or K <= 0:
            return 0.0

        d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)

        if option_type == "call":
            price = (
                S * self._normal_cdf(d1)
                - K * math.exp(-r * T) * self._normal_cdf(d2)
            )
        else:
            price = (
                K * math.exp(-r * T) * self._normal_cdf(-d2)
                - S * self._normal_cdf(-d1)
            )
        return max(price, 0.0)

    def calculate_greeks(
        self, S: float, K: float, T: float, r: float, sigma: float, option_type: str
    ) -> OptionGreeks:
        if T <= 0 or sigma <= 0 or S <= 0 or K <= 0:
            is_call = option_type == "call"
            if is_call:
                delta = 1.0 if S > K else 0.0
            else:
                delta = -1.0 if S < K else 0.0
            return OptionGreeks(
                delta=delta, gamma=0.0, theta=0.0, vega=0.0, rho=0.0,
                implied_volatility=0.0,
            )

        d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
        d2 = d1 - sigma * math.sqrt(T)
        sqrt_T = math.sqrt(T)
        is_call = option_type == "call"

        if is_call:
            delta = self._normal_cdf(d1)
        else:
            delta = self._normal_cdf(d1) - 1.0

        gamma = self._normal_pdf(d1) / (S * sigma * sqrt_T)

        if is_call:
            theta_annual = (
                -S * self._normal_pdf(d1) * sigma / (2.0 * sqrt_T)
                - r * K * math.exp(-r * T) * self._normal_cdf(d2)
            )
        else:
            theta_annual = (
                -S * self._normal_pdf(d1) * sigma / (2.0 * sqrt_T)
                + r * K * math.exp(-r * T) * self._normal_cdf(-d2)
            )
        theta_daily = theta_annual / 365.0

        vega_annual = S * self._normal_pdf(d1) * sqrt_T / 100.0

        if is_call:
            rho_annual = K * T * math.exp(-r * T) * self._normal_cdf(d2) / 100.0
        else:
            rho_annual = -K * T * math.exp(-r * T) * self._normal_cdf(-d2) / 100.0

        price = self.black_scholes_price(S, K, T, r, sigma, option_type)

        return OptionGreeks(
            delta=round(delta, 4),
            gamma=round(gamma, 4),
            theta=round(theta_daily, 4),
            vega=round(vega_annual, 4),
            rho=round(rho_annual, 4),
            implied_volatility=round(sigma, 4),
        )

    def calculate_implied_volatility(
        self,
        market_price: float,
        S: float,
        K: float,
        T: float,
        r: float,
        option_type: str,
        max_iterations: int = 100,
        tolerance: float = 1e-6,
    ) -> float:
        if T <= 0 or S <= 0 or K <= 0 or market_price <= 0:
            return 0.0

        intrinsic = max(S - K, 0.0) if option_type == "call" else max(K - S, 0.0)
        if market_price <= intrinsic + 0.01:
            return 0.01

        sigma = 0.3
        for _ in range(max_iterations):
            price = self.black_scholes_price(S, K, T, r, sigma, option_type)
            diff = price - market_price
            if abs(diff) < tolerance:
                return round(sigma, 6)

            d1 = (math.log(S / K) + (r + 0.5 * sigma ** 2) * T) / (sigma * math.sqrt(T))
            vega = S * self._normal_pdf(d1) * math.sqrt(T)
            if vega < 1e-12:
                break
            sigma -= diff / vega
            sigma = max(sigma, 0.001)
            sigma = min(sigma, 10.0)

        price_check = self.black_scholes_price(S, K, T, r, sigma, option_type)
        if abs(price_check - market_price) > tolerance * 100:
            sig_low, sig_high = 0.001, 5.0
            for _ in range(50):
                sig_mid = (sig_low + sig_high) / 2.0
                price_mid = self.black_scholes_price(S, K, T, r, sig_mid, option_type)
                if price_mid < market_price:
                    sig_low = sig_mid
                else:
                    sig_high = sig_mid
                if abs(price_mid - market_price) < tolerance:
                    return round(sig_mid, 6)
            sigma = (sig_low + sig_high) / 2.0

        return round(sigma, 6)

    def generate_options_chain(
        self, underlying_price: float, symbol: str
    ) -> OptionChain:
        self._option_counter = 0
        base_date = datetime.now()
        expiration_dates = [
            base_date + timedelta(days=7),
            base_date + timedelta(days=30),
            base_date + timedelta(days=90),
        ]
        atm_strike = round(underlying_price / 5) * 5
        strike_step = max(underlying_price * 0.02, 1.0)
        strike_step = round(strike_step / 0.5) * 0.5
        strikes = [round(atm_strike + i * strike_step, 2) for i in range(-5, 6)]

        base_iv = 0.30 + random.uniform(-0.05, 0.05)
        chains = {}

        for expiry in expiration_dates:
            dte = max((expiry - base_date).days, 1)
            T = self._days_to_years(dte)
            exp_str = expiry.strftime("%Y-%m-%d")
            calls = []
            puts = []

            for strike in strikes:
                moneyness = underlying_price / strike
                skew_adj = 0.0
                if moneyness < 1.0:
                    skew_adj = 0.05 * (1.0 - moneyness)
                elif moneyness > 1.0:
                    skew_adj = -0.02 * (moneyness - 1.0)

                term_adj = 0.02 * math.sqrt(T / 0.25)
                call_iv = base_iv + skew_adj + term_adj + random.uniform(-0.02, 0.02)
                put_iv = base_iv + skew_adj + 0.01 + term_adj + random.uniform(-0.02, 0.02)
                call_iv = max(call_iv, 0.05)
                put_iv = max(put_iv, 0.05)

                call_price = self.black_scholes_price(
                    underlying_price, strike, T, self._risk_free_rate, call_iv, "call"
                )
                put_price = self.black_scholes_price(
                    underlying_price, strike, T, self._risk_free_rate, put_iv, "put"
                )

                call_greeks = self.calculate_greeks(
                    underlying_price, strike, T, self._risk_free_rate, call_iv, "call"
                )
                put_greeks = self.calculate_greeks(
                    underlying_price, strike, T, self._risk_free_rate, put_iv, "put"
                )

                spread_pct = 0.02 + random.uniform(0, 0.03)
                call_spread = call_price * spread_pct
                put_spread = put_price * spread_pct

                call_vol = max(int(random.expovariate(1.0 / 500)), 0)
                put_vol = max(int(random.expovariate(1.0 / 400)), 0)
                call_oi = max(int(random.expovariate(1.0 / 2000)), 0)
                put_oi = max(int(random.expovariate(1.0 / 1800)), 0)

                calls.append(OptionContract(
                    symbol=f"{symbol}{expiry.strftime('%y%m%d')}C{int(strike * 1000):08d}",
                    underlying=symbol,
                    expiration=expiry,
                    strike=strike,
                    option_type=OptionType.CALL,
                    bid=round(max(call_price - call_spread, 0.01), 2),
                    ask=round(call_price + call_spread, 2),
                    last=round(call_price, 2),
                    volume=call_vol,
                    open_interest=call_oi,
                    iv=round(call_iv, 4),
                    greeks=call_greeks,
                ))

                puts.append(OptionContract(
                    symbol=f"{symbol}{expiry.strftime('%y%m%d')}P{int(strike * 1000):08d}",
                    underlying=symbol,
                    expiration=expiry,
                    strike=strike,
                    option_type=OptionType.PUT,
                    bid=round(max(put_price - put_spread, 0.01), 2),
                    ask=round(put_price + put_spread, 2),
                    last=round(put_price, 2),
                    volume=put_vol,
                    open_interest=put_oi,
                    iv=round(put_iv, 4),
                    greeks=put_greeks,
                ))

            chains[exp_str] = {"calls": calls, "puts": puts}

        return OptionChain(
            underlying=symbol,
            underlying_price=underlying_price,
            expiration_dates=expiration_dates,
            chains=chains,
        )

    def calculate_put_call_ratio(self, chain: OptionChain) -> Dict[str, Any]:
        total_call_vol = 0
        total_put_vol = 0
        total_call_oi = 0
        total_put_oi = 0

        for exp_str, chain_data in chain.chains.items():
            for call in chain_data.get("calls", []):
                total_call_vol += call.volume
                total_call_oi += call.open_interest
            for put in chain_data.get("puts", []):
                total_put_vol += put.volume
                total_put_oi += put.open_interest

        vol_ratio = total_put_vol / total_call_vol if total_call_vol > 0 else 1.0
        oi_ratio = total_put_oi / total_call_oi if total_call_oi > 0 else 1.0

        if vol_ratio > 1.2:
            signal = "bearish"
        elif vol_ratio < 0.8:
            signal = "bullish"
        else:
            signal = "neutral"

        return {
            "volume_ratio": round(vol_ratio, 3),
            "open_interest_ratio": round(oi_ratio, 3),
            "total_call_volume": total_call_vol,
            "total_put_volume": total_put_vol,
            "total_call_oi": total_call_oi,
            "total_put_oi": total_put_oi,
            "signal": signal,
        }

    def max_pain(self, chain: OptionChain) -> Dict[str, Any]:
        all_strikes: Dict[float, Dict[str, float]] = {}
        for exp_str, chain_data in chain.chains.items():
            calls = chain_data.get("calls", [])
            puts = chain_data.get("puts", [])
            for call in calls:
                strike = call.strike
                if strike not in all_strikes:
                    all_strikes[strike] = {"call_oi": 0, "put_oi": 0}
                all_strikes[strike]["call_oi"] += call.open_interest
            for put in puts:
                strike = put.strike
                if strike not in all_strikes:
                    all_strikes[strike] = {"call_oi": 0, "put_oi": 0}
                all_strikes[strike]["put_oi"] += put.open_interest

        total_call_oi = sum(v["call_oi"] for v in all_strikes.values())
        total_put_oi = sum(v["put_oi"] for v in all_strikes.values())

        pain_by_strike: Dict[float, float] = {}
        for test_strike in sorted(all_strikes.keys()):
            total_pain = 0.0
            for strike, oi_data in all_strikes.items():
                if strike < test_strike:
                    call_pain = oi_data["call_oi"] * (test_strike - strike)
                    total_pain += call_pain
                elif strike > test_strike:
                    put_pain = oi_data["put_oi"] * (strike - test_strike)
                    total_pain += put_pain
            pain_by_strike[test_strike] = total_pain

        max_pain_strike = min(pain_by_strike.items(), key=lambda x: x[1])[0] if pain_by_strike else chain.underlying_price
        max_pain_pain = pain_by_strike.get(max_pain_strike, 0)

        return {
            "max_pain_strike": max_pain_strike,
            "max_pain_pain": round(max_pain_pain, 2),
            "current_price": chain.underlying_price,
            "distance_to_max_pain": round(
                (max_pain_strike - chain.underlying_price) / chain.underlying_price * 100, 2
            ),
            "pain_by_strike": {k: round(v, 2) for k, v in sorted(pain_by_strike.items())},
        }

    def calculate_iv_surface(self, symbol: str) -> Dict[str, Any]:
        base_price = 100.0
        base_date = datetime.now()
        expirations = [7, 14, 30, 60, 90, 180, 365]
        moneyness_offsets = [-0.20, -0.10, -0.05, 0.0, 0.05, 0.10, 0.20]
        base_iv = 0.30

        surface = {}
        for dte in expirations:
            expiry = base_date + timedelta(days=dte)
            T = self._days_to_years(dte)
            exp_str = expiry.strftime("%Y-%m-%d")

            iv_by_moneyness = {}
            for offset in moneyness_offsets:
                strike = base_price * (1.0 + offset)
                smile_adj = 0.05 * offset ** 2
                skew_adj = -0.10 * offset
                term_adj = 0.03 * math.sqrt(T / 0.25)
                iv = base_iv + smile_adj + skew_adj + term_adj
                iv = max(iv, 0.05)
                moneyness_key = f"{offset:+.0%}"
                iv_by_moneyness[moneyness_key] = round(iv, 4)

            surface[exp_str] = iv_by_moneyness

        skew_metrics = {}
        for exp_str, data in surface.items():
            otm_put_iv = data.get("-20%", 0.3)
            atm_iv = data.get("+0%", 0.3)
            otm_call_iv = data.get("+20%", 0.3)
            skew_metrics[exp_str] = {
                "put_call_skew": round(otm_put_iv - otm_call_iv, 4),
                "smile_width": round(otm_put_iv + otm_call_iv - 2 * atm_iv, 4),
                "atm_iv": atm_iv,
            }

        return {
            "symbol": symbol,
            "base_iv": base_iv,
            "surface": surface,
            "skew_metrics": skew_metrics,
        }

    def suggest_straddle(
        self, chain: OptionChain, target_move: float = 5.0
    ) -> Dict[str, Any]:
        nearest_expiry = chain.expiration_dates[0] if chain.expiration_dates else datetime.now()
        exp_str = nearest_expiry.strftime("%Y-%m-%d")
        chain_data = chain.chains.get(exp_str, {})
        calls = chain_data.get("calls", [])
        puts = chain_data.get("puts", [])

        atm_strike = min(
            calls, key=lambda c: abs(c.strike - chain.underlying_price), default=None
        )
        if not atm_strike:
            return {"error": "No options found"}

        strike = atm_strike.strike
        call_contract = next((c for c in calls if c.strike == strike), None)
        put_contract = next((p for p in puts if p.strike == strike), None)

        if not call_contract or not put_contract:
            return {"error": "Straddle legs not found"}

        total_cost = call_contract.ask + put_contract.ask
        breakeven_up = strike + total_cost
        breakeven_down = strike - total_cost
        max_loss = total_cost
        max_gain_up = target_move - total_cost if target_move > total_cost else 0
        max_gain_down = target_move - total_cost if target_move > total_cost else 0
        days_to_exp = max((nearest_expiry - datetime.now()).days, 1)
        iv_rank = chain_data.get("calls", [None])[0].iv / 0.5 if chain_data.get("calls") else 0.6

        return {
            "strategy": "long_straddle",
            "underlying": chain.underlying,
            "current_price": chain.underlying_price,
            "expiration": exp_str,
            "strike": strike,
            "call_leg": call_contract.to_dict(),
            "put_leg": put_contract.to_dict(),
            "total_cost": round(total_cost, 2),
            "max_loss": round(max_loss, 2),
            "max_gain_upside": round(breakeven_up, 2),
            "max_gain_downside": round(breakeven_down, 2),
            "breakeven_up": round(breakeven_up, 2),
            "breakeven_down": round(breakeven_down, 2),
            "breakeven_range_pct": round((breakeven_up - breakeven_down) / chain.underlying_price * 100, 2),
            "days_to_expiration": days_to_exp,
            "total_delta": round(
                (call_contract.greeks.delta + put_contract.greeks.delta), 4
            ),
            "total_theta": round(
                (call_contract.greeks.theta + put_contract.greeks.theta), 4
            ),
            "total_vega": round(
                (call_contract.greeks.vega + put_contract.greeks.vega), 4
            ),
        }

    def calculate_strangle(
        self, chain: OptionChain, delta: float = 0.25
    ) -> Dict[str, Any]:
        nearest_expiry = chain.expiration_dates[0] if chain.expiration_dates else datetime.now()
        exp_str = nearest_expiry.strftime("%Y-%m-%d")
        chain_data = chain.chains.get(exp_str, {})
        calls = sorted(chain_data.get("calls", []), key=lambda c: c.strike)
        puts = sorted(chain_data.get("puts", []), key=lambda p: p.strike, reverse=True)

        call_strike = chain.underlying_price * 1.05
        put_strike = chain.underlying_price * 0.95

        best_call = None
        best_put = None
        best_call_dist = float("inf")
        best_put_dist = float("inf")

        for c in calls:
            dist = abs(c.greeks.delta - delta)
            if dist < best_call_dist:
                best_call_dist = dist
                best_call = c

        for p in puts:
            dist = abs(abs(p.greeks.delta) - delta)
            if dist < best_put_dist:
                best_put_dist = dist
                best_put = p

        if not best_call or not best_put:
            return {"error": "Could not find suitable options"}

        total_cost = best_call.ask + best_put.ask
        breakeven_up = best_call.strike + total_cost
        breakeven_down = best_put.strike - total_cost

        return {
            "strategy": "long_strangle",
            "underlying": chain.underlying,
            "current_price": chain.underlying_price,
            "expiration": exp_str,
            "call_leg": best_call.to_dict(),
            "put_leg": best_put.to_dict(),
            "total_cost": round(total_cost, 2),
            "max_loss": round(total_cost, 2),
            "breakeven_up": round(breakeven_up, 2),
            "breakeven_down": round(breakeven_down, 2),
            "breakeven_range_pct": round(
                (breakeven_up - breakeven_down) / chain.underlying_price * 100, 2
            ),
            "target_call_delta": delta,
            "target_put_delta": -delta,
            "actual_call_delta": best_call.greeks.delta,
            "actual_put_delta": best_put.greeks.delta,
            "net_delta": round(best_call.greeks.delta + best_put.greeks.delta, 4),
            "net_theta": round(best_call.greeks.theta + best_put.greeks.theta, 4),
            "net_vega": round(best_call.greeks.vega + best_put.greeks.vega, 4),
        }

    def butterfly_spread(
        self, chain: OptionChain, body_strike: Optional[float] = None
    ) -> Dict[str, Any]:
        nearest_expiry = chain.expiration_dates[0] if chain.expiration_dates else datetime.now()
        exp_str = nearest_expiry.strftime("%Y-%m-%d")
        chain_data = chain.chains.get(exp_str, {})
        calls = sorted(chain_data.get("calls", []), key=lambda c: c.strike)

        if not calls:
            return {"error": "No calls found"}

        if body_strike is None:
            body_strike = min(calls, key=lambda c: abs(c.strike - chain.underlying_price)).strike

        strikes = sorted(set(c.strike for c in calls))
        body_idx = None
        for i, s in enumerate(strikes):
            if abs(s - body_strike) < 0.01:
                body_idx = i
                break

        if body_idx is None:
            body_idx = min(range(len(strikes)), key=lambda i: abs(strikes[i] - body_strike))

        if body_idx <= 0 or body_idx >= len(strikes) - 1:
            return {"error": "Not enough strikes to form butterfly"}

        lower_strike = strikes[body_idx - 1]
        upper_strike = strikes[body_idx + 1]
        step = upper_strike - lower_strike

        long_lower = next((c for c in calls if c.strike == lower_strike), None)
        short_body1 = next((c for c in calls if c.strike == body_strike), None)
        short_body2 = next((c for c in calls if c.strike == body_strike), None)
        long_upper = next((c for c in calls if c.strike == upper_strike), None)

        if not all([long_lower, short_body1, long_upper]):
            return {"error": "Could not construct butterfly legs"}

        net_debit = long_lower.ask - 2 * short_body1.bid + long_upper.ask
        max_profit = step - net_debit if net_debit < step else 0.0
        max_loss = net_debit

        return {
            "strategy": "butterfly_spread",
            "underlying": chain.underlying,
            "current_price": chain.underlying_price,
            "expiration": exp_str,
            "lower_wing": long_lower.to_dict(),
            "body": short_body1.to_dict(),
            "upper_wing": long_upper.to_dict(),
            "wing_width": round(step, 2),
            "net_debit": round(net_debit, 2),
            "max_profit": round(max_profit, 2),
            "max_loss": round(max_loss, 2),
            "profit_loss_ratio": round(max_profit / max_loss if max_loss > 0 else 0, 2),
            "breakeven_lower": round(lower_strike + net_debit, 2),
            "breakeven_upper": round(upper_strike - net_debit, 2),
            "max_profit_at": round(body_strike, 2),
            "net_delta": round(
                long_lower.greeks.delta
                - 2 * short_body1.greeks.delta
                + long_upper.greeks.delta,
                4,
            ),
            "net_theta": round(
                long_lower.greeks.theta
                - 2 * short_body1.greeks.theta
                + long_upper.greeks.theta,
                4,
            ),
        }

    def iron_condor(self, chain: OptionChain) -> Dict[str, Any]:
        nearest_expiry = chain.expiration_dates[0] if chain.expiration_dates else datetime.now()
        exp_str = nearest_expiry.strftime("%Y-%m-%d")
        chain_data = chain.chains.get(exp_str, {})
        calls = sorted(chain_data.get("calls", []), key=lambda c: c.strike)
        puts = sorted(chain_data.get("puts", []), key=lambda p: p.strike)

        if len(calls) < 4 or len(puts) < 4:
            return {"error": "Not enough options for iron condor"}

        atm = min(calls, key=lambda c: abs(c.strike - chain.underlying_price)).strike
        strikes = sorted(set(c.strike for c in calls))

        atm_idx = 0
        for i, s in enumerate(strikes):
            if abs(s - atm) < 0.01:
                atm_idx = i
                break

        if atm_idx < 2 or atm_idx >= len(strikes) - 2:
            return {"error": "Not enough strikes around ATM"}

        short_put_strike = strikes[atm_idx - 1]
        long_put_strike = strikes[atm_idx - 2]
        short_call_strike = strikes[atm_idx + 1]
        long_call_strike = strikes[atm_idx + 2]

        short_put = next((p for p in puts if p.strike == short_put_strike), None)
        long_put = next((p for p in puts if p.strike == long_put_strike), None)
        short_call = next((c for c in calls if c.strike == short_call_strike), None)
        long_call = next((c for c in calls if c.strike == long_call_strike), None)

        if not all([short_put, long_put, short_call, long_call]):
            return {"error": "Could not find all iron condor legs"}

        put_spread_cost = short_put.bid - long_put.ask
        call_spread_cost = short_call.bid - long_call.ask
        net_credit = put_spread_cost + call_spread_cost

        put_width = short_put_strike - long_put_strike
        call_width = long_call_strike - short_call_strike
        max_width = max(put_width, call_width)

        max_profit = net_credit if net_credit > 0 else 0
        max_loss = max_width - net_credit if net_credit < max_width else 0

        return {
            "strategy": "iron_condor",
            "underlying": chain.underlying,
            "current_price": chain.underlying_price,
            "expiration": exp_str,
            "long_put": long_put.to_dict(),
            "short_put": short_put.to_dict(),
            "short_call": short_call.to_dict(),
            "long_call": long_call.to_dict(),
            "net_credit": round(net_credit, 2),
            "max_profit": round(max_profit, 2),
            "max_loss": round(max_loss, 2),
            "profit_loss_ratio": round(max_profit / max_loss if max_loss > 0 else 0, 2),
            "breakeven_lower": round(short_put_strike - net_credit, 2),
            "breakeven_upper": round(short_call_strike + net_credit, 2),
            "profit_zone_lower": round(short_put_strike - net_credit, 2),
            "profit_zone_upper": round(short_call_strike + net_credit, 2),
            "wing_width": round(max_width, 2),
            "net_delta": round(
                long_put.greeks.delta
                + short_put.greeks.delta
                + short_call.greeks.delta
                + long_call.greeks.delta,
                4,
            ),
            "net_theta": round(
                long_put.greeks.theta
                + short_put.greeks.theta
                + short_call.greeks.theta
                + long_call.greeks.theta,
                4,
            ),
            "net_vega": round(
                long_put.greeks.vega
                + short_put.greeks.vega
                + short_call.greeks.vega
                + long_call.greeks.vega,
                4,
            ),
        }

    def covered_call(
        self, position: Dict[str, Any], chain: OptionChain
    ) -> Dict[str, Any]:
        shares = position.get("shares", 100)
        avg_cost = position.get("avg_cost", chain.underlying_price)

        nearest_expiry = chain.expiration_dates[0] if chain.expiration_dates else datetime.now()
        exp_str = nearest_expiry.strftime("%Y-%m-%d")
        chain_data = chain.chains.get(exp_str, {})
        calls = sorted(chain_data.get("calls", []), key=lambda c: c.strike)

        otm_calls = [
            c for c in calls
            if c.strike >= chain.underlying_price and c.volume > 0
        ]
        if not otm_calls:
            otm_calls = calls

        best_call = None
        best_yield = -1
        for c in otm_calls:
            if c.strike > chain.underlying_price:
                premium_yield = c.bid / chain.underlying_price
                if premium_yield > best_yield:
                    best_yield = premium_yield
                    best_call = c

        if not best_call and calls:
            best_call = min(calls, key=lambda c: abs(c.strike - chain.underlying_price * 1.03))

        if not best_call:
            return {"error": "No suitable call found"}

        contracts = shares // 100
        total_premium = best_call.bid * contracts * 100
        cost_basis = avg_cost * shares
        max_gain = total_premium + (best_call.strike - avg_cost) * shares
        max_gain_pct = (max_gain / cost_basis * 100) if cost_basis > 0 else 0
        downside_buffer = best_call.bid / chain.underlying_price * 100
        breakeven = avg_cost - best_call.bid

        return {
            "strategy": "covered_call",
            "underlying": chain.underlying,
            "current_price": chain.underlying_price,
            "shares_held": shares,
            "avg_cost": round(avg_cost, 2),
            "expiration": exp_str,
            "call_option": best_call.to_dict(),
            "contracts": contracts,
            "total_premium": round(total_premium, 2),
            "cost_basis": round(cost_basis, 2),
            "max_gain": round(max_gain, 2),
            "max_gain_pct": round(max_gain_pct, 2),
            "max_loss": round(cost_basis - total_premium, 2),
            "downside_buffer_pct": round(downside_buffer, 2),
            "breakeven": round(breakeven, 2),
            "return_if_called": round(
                ((best_call.strike - avg_cost + best_call.bid) / avg_cost * 100) if avg_cost > 0 else 0,
                2,
            ),
            "annualized_yield": round(
                best_yield * (365 / max((nearest_expiry - datetime.now()).days, 1)) * 100, 2
            ),
        }

    def protective_put(
        self, position: Dict[str, Any], chain: OptionChain
    ) -> Dict[str, Any]:
        shares = position.get("shares", 100)
        avg_cost = position.get("avg_cost", chain.underlying_price)

        nearest_expiry = chain.expiration_dates[0] if chain.expiration_dates else datetime.now()
        exp_str = nearest_expiry.strftime("%Y-%m-%d")
        chain_data = chain.chains.get(exp_str, {})
        puts = sorted(chain_data.get("puts", []), key=lambda p: p.strike)

        if not puts:
            return {"error": "No puts found"}

        best_put = None
        best_value = float("inf")
        for p in puts:
            if p.strike < chain.underlying_price:
                cost_ratio = p.ask / (chain.underlying_price - p.strike)
                if cost_ratio < best_value:
                    best_value = cost_ratio
                    best_put = p

        if not best_put:
            best_put = min(puts, key=lambda p: abs(p.strike - chain.underlying_price * 0.95))

        contracts = shares // 100
        total_cost = best_put.ask * contracts * 100
        total_cost_pct = total_cost / (chain.underlying_price * shares) * 100

        protected_value = best_put.strike * shares - total_cost
        max_loss = (chain.underlying_price - best_put.strike) * shares + total_cost
        max_loss_pct = max_loss / (chain.underlying_price * shares) * 100

        upside = max(0, (chain.underlying_price * 2 - best_put.strike) * shares - total_cost)

        return {
            "strategy": "protective_put",
            "underlying": chain.underlying,
            "current_price": chain.underlying_price,
            "shares_held": shares,
            "avg_cost": round(avg_cost, 2),
            "expiration": exp_str,
            "put_option": best_put.to_dict(),
            "contracts": contracts,
            "total_cost": round(total_cost, 2),
            "cost_as_pct_of_position": round(total_cost_pct, 2),
            "protected_floor": round(best_put.strike, 2),
            "protected_value": round(protected_value, 2),
            "max_loss": round(max_loss, 2),
            "max_loss_pct": round(max_loss_pct, 2),
            "breakeven": round(chain.underlying_price + best_put.ask, 2),
            "max_gain": "unlimited (reduced by put cost)",
            "downside_protection_pct": round(
                (1 - max_loss / (chain.underlying_price * shares)) * 100, 2
            ),
        }

    def calculate_expected_move(
        self, symbol: str, days: int, underlying_price: float = 100.0,
        iv: float = 0.30
    ) -> Dict[str, Any]:
        T = self._days_to_years(days)
        expected_move_abs = underlying_price * iv * math.sqrt(T)
        expected_move_pct = iv * math.sqrt(T) * 100

        upper_1sd = underlying_price + expected_move_abs
        lower_1sd = underlying_price - expected_move_abs
        upper_2sd = underlying_price + 2 * expected_move_abs
        lower_2sd = underlying_price - 2 * expected_move_abs

        dte_dates = [
            (1, "1 day"),
            (7, "1 week"),
            (14, "2 weeks"),
            (30, "1 month"),
            (60, "2 months"),
            (90, "3 months"),
        ]
        move_by_period = {}
        for d, label in dte_dates:
            t = self._days_to_years(d)
            move = underlying_price * iv * math.sqrt(t)
            move_by_period[label] = {
                "absolute": round(move, 2),
                "percentage": round(iv * math.sqrt(t) * 100, 2),
                "upper_1sd": round(underlying_price + move, 2),
                "lower_1sd": round(underlying_price - move, 2),
            }

        call_strike = round((underlying_price + expected_move_abs) / 5) * 5
        put_strike = round((underlying_price - expected_move_abs) / 5) * 5
        straddle_cost = (
            self.black_scholes_price(underlying_price, underlying_price, T, self._risk_free_rate, iv, "call")
            + self.black_scholes_price(underlying_price, underlying_price, T, self._risk_free_rate, iv, "put")
        )

        return {
            "symbol": symbol,
            "current_price": underlying_price,
            "implied_volatility": iv,
            "days": days,
            "expected_move_absolute": round(expected_move_abs, 2),
            "expected_move_percentage": round(expected_move_pct, 2),
            "upper_1sd": round(upper_1sd, 2),
            "lower_1sd": round(lower_1sd, 2),
            "upper_2sd": round(upper_2sd, 2),
            "lower_2sd": round(lower_2sd, 2),
            "probability_within_range": f"{68:.1f}%",
            "probability_within_2sd": f"{95:.1f}%",
            "atm_straddle_cost": round(straddle_cost, 2),
            "straddle_as_pct_of_price": round(straddle_cost / underlying_price * 100, 2),
            "implied_move_by_period": move_by_period,
        }

    def get_options_flow(self, symbol: str) -> Dict[str, Any]:
        rng = random.Random(hash(symbol) + datetime.now().day)
        flow_items = []
        strikes_range = 10
        base_price = 100.0 + rng.uniform(-10, 10)

        for _ in range(rng.randint(5, 15)):
            is_call = rng.random() > 0.5
            strike_offset = rng.uniform(-0.10, 0.10)
            strike = round((base_price * (1 + strike_offset)) / 5) * 5
            size = rng.randint(10, 500) * 100
            premium = rng.uniform(0.50, 5.00) * size / 100
            iv = rng.uniform(0.15, 0.60)
            dte = rng.choice([7, 14, 30, 45, 60, 90])
            spot_price = base_price
            moneyness = strike / spot_price
            if is_call:
                itm = moneyness < 1.0
            else:
                itm = moneyness > 1.0

            unusual_score = size * premium / 10000
            if unusual_score > 10:
                category = "sweep"
            elif unusual_score > 5:
                category = "block"
            elif size > 10000:
                category = "large"
            else:
                category = "regular"

            flow_items.append({
                "symbol": f"{symbol}{datetime.now().strftime('%y%m%d')}{'C' if is_call else 'P'}{int(strike * 1000):08d}",
                "type": "call" if is_call else "put",
                "strike": strike,
                "expiry_days": dte,
                "size": size,
                "premium": round(premium, 2),
                "total_cost": round(premium * size / 100, 2),
                "iv": round(iv, 4),
                "itm": itm,
                "category": category,
                "unusual_score": round(unusual_score, 2),
                "timestamp": datetime.now().isoformat(),
            })

        flow_items.sort(key=lambda x: x["total_cost"], reverse=True)

        total_call_volume = sum(
            f["size"] for f in flow_items if f["type"] == "call"
        )
        total_put_volume = sum(
            f["size"] for f in flow_items if f["type"] == "put"
        )
        unusual = [f for f in flow_items if f["category"] in ("sweep", "block")]

        return {
            "symbol": symbol,
            "flow_items": flow_items[:20],
            "total_flow": len(flow_items),
            "total_call_volume": total_call_volume,
            "total_put_volume": total_put_volume,
            "call_put_volume_ratio": round(
                total_call_volume / total_put_volume if total_put_volume > 0 else 0, 2
            ),
            "unusual_activity": unusual[:10],
            "total_premium_flow": round(
                sum(f["total_cost"] for f in flow_items), 2
            ),
            "avg_iv": round(
                sum(f["iv"] for f in flow_items) / max(len(flow_items), 1), 4
            ),
        }
