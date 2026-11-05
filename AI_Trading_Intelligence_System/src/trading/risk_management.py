"""
Risk Management — Portfolio risk analysis, VaR, stress testing, exposure limits.
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/risk_management.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
import random
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


# Purpose: Define the class `RiskMetrics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class RiskMetrics:
    var_95: float = 0.0
    var_99: float = 0.0
    cvar_95: float = 0.0
    sharpe_ratio: float = 0.0
    sortino_ratio: float = 0.0
    max_drawdown: float = 0.0
    current_drawdown: float = 0.0
    beta: float = 0.0
    alpha: float = 0.0
    information_ratio: float = 0.0
    treynor_ratio: float = 0.0
    calmar_ratio: float = 0.0
    volatility: float = 0.0
    downside_deviation: float = 0.0


# Purpose: Define the class `RiskManager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RiskManager:
    """Full risk management system with VaR, stress testing, and exposure controls."""

    TRADING_DAYS_PER_YEAR = 252

    # ── helpers ────────────────────────────────────────────────────────────
    @staticmethod
    def _mean(values: List[float]) -> float:
        if not values:
            return 0.0
        return sum(values) / len(values)

    @staticmethod
    def _std(values: List[float], ddof: int = 1) -> float:
        n = len(values)
        if n <= ddof:
            return 0.0
        m = sum(values) / n
        var = sum((x - m) ** 2 for x in values) / (n - ddof)
        return math.sqrt(var)

    @staticmethod
    def _percentile(sorted_vals: List[float], p: float) -> float:
        if not sorted_vals:
            return 0.0
        k = (len(sorted_vals) - 1) * p
        f = math.floor(k)
        c = math.ceil(k)
        if f == c:
            return sorted_vals[int(k)]
        return sorted_vals[f] * (c - k) + sorted_vals[c] * (k - f)

    @staticmethod
    def _sort_returns(returns: List[float]) -> List[float]:
        return sorted(returns)

    @staticmethod
    def _annualize_return(daily_return: float) -> float:
        return (1 + daily_return) ** RiskManager.TRADING_DAYS_PER_YEAR - 1

    # ── VaR methods ────────────────────────────────────────────────────────
    def calculate_var(
        self,
        portfolio_returns: List[float],
        confidence: float = 0.95,
        method: str = "historical",
    ) -> float:
        if not portfolio_returns:
            return 0.0

        if method == "historical":
            sorted_r = self._sort_returns(portfolio_returns)
            idx = int((1 - confidence) * len(sorted_r))
            idx = max(0, min(idx, len(sorted_r) - 1))
            return -sorted_r[idx]

        if method == "parametric":
            mu = self._mean(portfolio_returns)
            sigma = self._std(portfolio_returns)
            # inverse normal approximation (Beasley-Springer-Moro)
            z = self._norm_ppf(1 - confidence)
            return -(mu + z * sigma)

        if method == "monte_carlo":
            mu = self._mean(portfolio_returns)
            sigma = self._std(portfolio_returns)
            sims = [random.gauss(mu, sigma) for _ in range(10_000)]
            sorted_sims = self._sort_returns(sims)
            idx = int((1 - confidence) * len(sorted_sims))
            return -sorted_sims[max(0, min(idx, len(sorted_sims) - 1))]

        raise ValueError(f"Unknown VaR method: {method}")

    @staticmethod
    def _norm_ppf(p: float) -> float:
        """Rational approximation of the normal inverse CDF (Abramowitz & Stegun 26.2.23)."""
        if p <= 0 or p >= 1:
            raise ValueError("p must be in (0,1)")
        if p < 0.5:
            return -RiskManager._norm_ppf(1 - p)
        t = math.sqrt(-2 * math.log(1 - p))
        c0, c1, c2 = 2.515517, 0.802853, 0.010328
        d1, d2, d3 = 1.432788, 0.189269, 0.001308
        return t - (c0 + c1 * t + c2 * t * t) / (1 + d1 * t + d2 * t * t + d3 * t * t * t)

    def calculate_cvar(
        self, portfolio_returns: List[float], confidence: float = 0.95
    ) -> float:
        if not portfolio_returns:
            return 0.0
        sorted_r = self._sort_returns(portfolio_returns)
        cutoff = int((1 - confidence) * len(sorted_r))
        cutoff = max(1, cutoff)
        tail = sorted_r[:cutoff]
        return -self._mean(tail)

    # ── ratio methods ──────────────────────────────────────────────────────
    def calculate_sharpe(
        self, returns: List[float], risk_free_rate: float = 0.05
    ) -> float:
        if not returns:
            return 0.0
        excess = [r - risk_free_rate / self.TRADING_DAYS_PER_YEAR for r in returns]
        sigma = self._std(excess)
        if sigma == 0:
            return 0.0
        return self._mean(excess) / sigma * math.sqrt(self.TRADING_DAYS_PER_YEAR)

    def calculate_sortino(
        self, returns: List[float], risk_free_rate: float = 0.05
    ) -> float:
        if not returns:
            return 0.0
        excess = [r - risk_free_rate / self.TRADING_DAYS_PER_YEAR for r in returns]
        downside = [min(r, 0) ** 2 for r in excess]
        dd = math.sqrt(sum(downside) / len(downside)) if downside else 0.0
        if dd == 0:
            return 0.0
        return self._mean(excess) / dd * math.sqrt(self.TRADING_DAYS_PER_YEAR)

    def calculate_max_drawdown(self, equity_curve: List[float]) -> float:
        if not equity_curve or len(equity_curve) < 2:
            return 0.0
        peak = equity_curve[0]
        max_dd = 0.0
        for val in equity_curve:
            if val > peak:
                peak = val
            dd = (peak - val) / peak if peak != 0 else 0.0
            if dd > max_dd:
                max_dd = dd
        return max_dd

    def calculate_beta(
        self, asset_returns: List[float], market_returns: List[float]
    ) -> float:
        if not asset_returns or not market_returns:
            return 0.0
        n = min(len(asset_returns), len(market_returns))
        a = asset_returns[:n]
        m = market_returns[:n]
        mu_a = self._mean(a)
        mu_m = self._mean(m)
        cov = sum((a[i] - mu_a) * (m[i] - mu_m) for i in range(n)) / (n - 1) if n > 1 else 0.0
        var_m = self._std(m) ** 2
        if var_m == 0:
            return 0.0
        return cov / var_m

    def calculate_alpha(
        self,
        asset_returns: List[float],
        market_returns: List[float],
        risk_free_rate: float = 0.05,
    ) -> float:
        beta = self.calculate_beta(asset_returns, market_returns)
        asset_annual = self._annualize_return(self._mean(asset_returns))
        market_annual = self._annualize_return(self._mean(market_returns))
        return asset_annual - (risk_free_rate + beta * (market_annual - risk_free_rate))

    def calculate_information_ratio(
        self, returns: List[float], benchmark_returns: List[float]
    ) -> float:
        if not returns or not benchmark_returns:
            return 0.0
        n = min(len(returns), len(benchmark_returns))
        active = [returns[i] - benchmark_returns[i] for i in range(n)]
        te = self._std(active)
        if te == 0:
            return 0.0
        return self._mean(active) / te * math.sqrt(self.TRADING_DAYS_PER_YEAR)

    def calculate_volatility(
        self, returns: List[float], period: int = 20, annualize: bool = True
    ) -> float:
        if not returns:
            return 0.0
        if len(returns) <= period:
            vol = self._std(returns)
        else:
            vol = self._std(returns[-period:])
        if annualize:
            vol *= math.sqrt(self.TRADING_DAYS_PER_YEAR)
        return vol

    # ── portfolio-level ────────────────────────────────────────────────────
    def calculate_portfolio_var(
        self,
        weights: List[float],
        returns: List[float],
        covariance: List[List[float]],
    ) -> float:
        n = len(weights)
        if n == 0:
            return 0.0
        mu = self._mean(returns) if returns else 0.0
        portfolio_return = mu
        portfolio_var = 0.0
        for i in range(n):
            for j in range(n):
                portfolio_var += weights[i] * weights[j] * covariance[i][j]
        return math.sqrt(max(portfolio_var, 0.0))

    def monte_carlo_var(
        self,
        returns: List[float],
        n_simulations: int = 10_000,
        horizon: int = 10,
    ) -> float:
        if not returns:
            return 0.0
        mu = self._mean(returns)
        sigma = self._std(returns)
        terminal_values: List[float] = []
        for _ in range(n_simulations):
            path_value = 1.0
            for _ in range(horizon):
                shock = random.gauss(mu, sigma)
                path_value *= 1 + shock
            terminal_values.append(path_value - 1.0)
        sorted_vals = self._sort_returns(terminal_values)
        idx = int(0.05 * len(sorted_vals))
        return -sorted_vals[max(0, min(idx, len(sorted_vals) - 1))]

    # ── Greeks exposure ────────────────────────────────────────────────────
    def calculate_greeks_exposure(
        self, options_positions: List[Dict[str, Any]]
    ) -> Dict[str, float]:
        total_delta = 0.0
        total_gamma = 0.0
        total_vega = 0.0
        total_theta = 0.0
        total_cost = 0.0

        for pos in options_positions:
            qty = pos.get("quantity", 0)
            delta = pos.get("delta", 0.0)
            gamma = pos.get("gamma", 0.0)
            vega = pos.get("vega", 0.0)
            theta = pos.get("theta", 0.0)
            price = pos.get("price", 0.0)
            multiplier = pos.get("multiplier", 100)
            total_delta += qty * delta * multiplier
            total_gamma += qty * gamma * multiplier
            total_vega += qty * vega * multiplier
            total_theta += qty * theta * multiplier
            total_cost += qty * price * multiplier

        return {
            "net_delta": total_delta,
            "net_gamma": total_gamma,
            "net_vega": total_vega,
            "net_theta": total_theta,
            "delta_exposure": total_delta,
            "delta_dollar": total_delta * (total_cost / total_delta if total_delta else 0),
            "gamma_exposure": total_gamma,
            "vega_exposure": total_vega,
            "theta_decay": total_theta,
        }

    # ── stress testing ─────────────────────────────────────────────────────
    def stress_test(
        self, portfolio: Dict[str, Any], scenarios: List[Dict[str, Any]]
    ) -> List[Dict[str, Any]]:
        results = []
        total_value = portfolio.get("total_value", 0)
        positions = portfolio.get("positions", [])

        for scenario in scenarios:
            name = scenario.get("name", "Unnamed")
            shocks = scenario.get("shocks", {})
            scenario_pnl = 0.0
            position_impacts: List[Dict[str, Any]] = []

            for pos in positions:
                symbol = pos.get("symbol", "")
                value = pos.get("market_value", 0)
                sector = pos.get("sector", "")
                shock_pct = shocks.get(symbol, shocks.get(sector, 0.0))
                impact = value * shock_pct
                scenario_pnl += impact
                position_impacts.append({
                    "symbol": symbol,
                    "market_value": value,
                    "shock": shock_pct,
                    "impact": impact,
                })

            results.append({
                "scenario": name,
                "portfolio_impact": scenario_pnl,
                "portfolio_impact_pct": scenario_pnl / total_value if total_value else 0,
                "stressed_value": total_value + scenario_pnl,
                "positions": position_impacts,
            })

        return results

    # ── position limits ────────────────────────────────────────────────────
    def check_position_limits(
        self, positions: List[Dict[str, Any]], limits: Dict[str, Any]
    ) -> Dict[str, Any]:
        violations: List[Dict[str, Any]] = []
        total_value = sum(p.get("market_value", 0) for p in positions)
        max_position_pct = limits.get("max_position_pct", 0.25)
        max_sector_pct = limits.get("max_sector_pct", 0.35)
        max_leverage = limits.get("max_leverage", 1.0)

        # individual position checks
        for pos in positions:
            value = pos.get("market_value", 0)
            pct = value / total_value if total_value else 0
            if pct > max_position_pct:
                violations.append({
                    "type": "position_concentration",
                    "symbol": pos.get("symbol", ""),
                    "current_pct": pct,
                    "limit_pct": max_position_pct,
                    "excess": pct - max_position_pct,
                })

        # sector checks
        sector_values: Dict[str, float] = {}
        for pos in positions:
            s = pos.get("sector", "unknown")
            sector_values[s] = sector_values.get(s, 0) + pos.get("market_value", 0)
        for sector, val in sector_values.items():
            pct = val / total_value if total_value else 0
            if pct > max_sector_pct:
                violations.append({
                    "type": "sector_concentration",
                    "sector": sector,
                    "current_pct": pct,
                    "limit_pct": max_sector_pct,
                    "excess": pct - max_sector_pct,
                })

        # leverage check
        long_total = sum(p.get("market_value", 0) for p in positions if p.get("market_value", 0) > 0)
        short_total = sum(abs(p.get("market_value", 0)) for p in positions if p.get("market_value", 0) < 0)
        net_exposure = long_total + short_total
        gross_leverage = net_exposure / total_value if total_value else 0
        if gross_leverage > max_leverage:
            violations.append({
                "type": "leverage",
                "current_leverage": gross_leverage,
                "limit_leverage": max_leverage,
                "excess": gross_leverage - max_leverage,
            })

        return {
            "compliant": len(violations) == 0,
            "violations": violations,
            "total_positions": len(positions),
            "total_value": total_value,
        }

    # ── correlation risk ───────────────────────────────────────────────────
    def correlation_risk(
        self, returns_matrix: Dict[str, List[float]]
    ) -> Dict[str, Any]:
        symbols = list(returns_matrix.keys())
        n = len(symbols)
        correlation: Dict[str, Dict[str, float]] = {}
        high_correlations: List[Dict[str, Any]] = []

        for i in range(n):
            correlation[symbols[i]] = {}
            for j in range(n):
                a = returns_matrix[symbols[i]]
                b = returns_matrix[symbols[j]]
                length = min(len(a), len(b))
                if length < 2:
                    correlation[symbols[i]][symbols[j]] = 0.0
                    continue
                a_s = a[:length]
                b_s = b[:length]
                ma = self._mean(a_s)
                mb = self._mean(b_s)
                cov = sum((a_s[k] - ma) * (b_s[k] - mb) for k in range(length)) / (length - 1)
                sa = self._std(a_s)
                sb = self._std(b_s)
                corr = cov / (sa * sb) if sa * sb != 0 else 0.0
                correlation[symbols[i]][symbols[j]] = corr

                if i < j and corr > 0.8:
                    high_correlations.append({
                        "pair": (symbols[i], symbols[j]),
                        "correlation": corr,
                    })

        # avg correlation (off-diagonal)
        off_diag: List[float] = []
        for i in range(n):
            for j in range(i + 1, n):
                off_diag.append(correlation[symbols[i]][symbols[j]])
        avg_correlation = self._mean(off_diag) if off_diag else 0.0

        return {
            "correlation_matrix": correlation,
            "average_correlation": avg_correlation,
            "high_correlations": high_correlations,
            "diversification_benefit": 1 - avg_correlation,
        }

    # ── tail risk ──────────────────────────────────────────────────────────
    def tail_risk_analysis(self, returns: List[float]) -> Dict[str, Any]:
        if not returns:
            return {"kurtosis": 0, "skewness": 0, "left_tail_ratio": 0,
                    "right_tail_ratio": 0, "tail_ratio": 0}
        n = len(returns)
        mu = self._mean(returns)
        sigma = self._std(returns)
        if sigma == 0:
            return {"kurtosis": 0, "skewness": 0, "left_tail_ratio": 0,
                    "right_tail_ratio": 0, "tail_ratio": 0}

        # skewness (Fisher)
        m3 = sum(((x - mu) / sigma) ** 3 for x in returns) / n
        # kurtosis (excess)
        m4 = sum(((x - mu) / sigma) ** 4 for x in returns) / n
        kurtosis = m4 - 3

        sorted_r = self._sort_returns(returns)
        p5 = self._percentile(sorted_r, 0.05)
        p95 = self._percentile(sorted_r, 0.95)
        left_tail = abs(p5)
        right_tail = p95 if p95 != 0 else 1e-12
        tail_ratio = right_tail / left_tail if left_tail != 0 else float("inf")

        return {
            "kurtosis": kurtosis,
            "skewness": m3,
            "left_tail_ratio": left_tail,
            "right_tail_ratio": right_tail,
            "tail_ratio": tail_ratio,
            "var_5pct": -p5,
            "var_95pct": -p95,
            "negative_days": sum(1 for r in returns if r < 0),
            "positive_days": sum(1 for r in returns if r >= 0),
        }

    # ── full risk report ───────────────────────────────────────────────────
    def generate_risk_report(self, portfolio: Dict[str, Any]) -> Dict[str, Any]:
        returns = portfolio.get("returns", [])
        market_returns = portfolio.get("market_returns", [])
        positions = portfolio.get("positions", [])
        equity_curve = portfolio.get("equity_curve", [])
        weights = portfolio.get("weights", [])
        covariance = portfolio.get("covariance", [])
        risk_free_rate = portfolio.get("risk_free_rate", 0.05)

        report: Dict[str, Any] = {
            "var_95": self.calculate_var(returns, 0.95),
            "var_99": self.calculate_var(returns, 0.99),
            "cvar_95": self.calculate_cvar(returns, 0.95),
            "sharpe_ratio": self.calculate_sharpe(returns, risk_free_rate),
            "sortino_ratio": self.calculate_sortino(returns, risk_free_rate),
            "max_drawdown": self.calculate_max_drawdown(equity_curve) if equity_curve else 0,
            "volatility": self.calculate_volatility(returns),
            "beta": self.calculate_beta(returns, market_returns) if market_returns else 0,
            "alpha": self.calculate_alpha(returns, market_returns, risk_free_rate) if market_returns else 0,
            "information_ratio": self.calculate_information_ratio(returns, market_returns) if market_returns else 0,
            "tail_risk": self.tail_risk_analysis(returns),
        }

        if equity_curve:
            report["current_drawdown"] = self._current_drawdown(equity_curve)

        if weights and covariance:
            report["portfolio_var"] = self.calculate_portfolio_var(weights, returns, covariance)

        # position concentration
        total_value = sum(p.get("market_value", 0) for p in positions)
        if total_value > 0 and positions:
            largest = max(p.get("market_value", 0) for p in positions)
            report["concentration"] = {
                "largest_position_pct": largest / total_value,
                "num_positions": len(positions),
            }

        return report

    @staticmethod
    def _current_drawdown(equity_curve: List[float]) -> float:
        if not equity_curve:
            return 0.0
        peak = equity_curve[0]
        for v in equity_curve:
            if v > peak:
                peak = v
        current = equity_curve[-1]
        return (peak - current) / peak if peak != 0 else 0.0
