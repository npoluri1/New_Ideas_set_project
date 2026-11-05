"""
Portfolio Management — Position tracking, P&L, allocation, rebalancing, performance.
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/portfolio_management.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional, Tuple


# Purpose: Define the class `PortfolioPosition` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class PortfolioPosition:
    symbol: str = ""
    quantity: float = 0.0
    avg_entry: float = 0.0
    current_price: float = 0.0
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0
    weight: float = 0.0
    sector: str = ""
    asset_class: str = ""
    cost_basis: float = 0.0
    tax_lots: List[Dict[str, Any]] = field(default_factory=list)


# Purpose: Define the class `PortfolioSnapshot` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class PortfolioSnapshot:
    timestamp: str = ""
    total_value: float = 0.0
    cash: float = 0.0
    positions_value: float = 0.0
    daily_pnl: float = 0.0
    total_pnl: float = 0.0
    positions: List[PortfolioPosition] = field(default_factory=list)


# Purpose: Define the class `PerformanceMetrics` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class PerformanceMetrics:
    total_return: float = 0.0
    annual_return: float = 0.0
    sharpe: float = 0.0
    sortino: float = 0.0
    max_drawdown: float = 0.0
    win_rate: float = 0.0
    profit_factor: float = 0.0
    avg_trade_pnl: float = 0.0


TRADING_DAYS_PER_YEAR = 252


# Purpose: Define the class `PortfolioManager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PortfolioManager:
    """Complete portfolio management with position tracking, P&L, rebalancing, performance."""

    def __init__(self, initial_cash: float = 0.0):
        self.positions: Dict[str, PortfolioPosition] = {}
        self.cash: float = initial_cash
        self.initial_cash: float = initial_cash
        self.trade_history: List[Dict[str, Any]] = []
        self.dividend_history: List[Dict[str, Any]] = []
        self.equity_history: List[Dict[str, Any]] = []
        self.total_realized_pnl: float = 0.0

    # ── helpers ────────────────────────────────────────────────────────────
    @staticmethod
    def _mean(values: List[float]) -> float:
        return sum(values) / len(values) if values else 0.0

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

    def _norm_ppf(self, p: float) -> float:
        if p <= 0 or p >= 1:
            raise ValueError("p must be in (0,1)")
        if p < 0.5:
            return -self._norm_ppf(1 - p)
        t = math.sqrt(-2 * math.log(1 - p))
        c0, c1, c2 = 2.515517, 0.802853, 0.010328
        d1, d2, d3 = 1.432788, 0.189269, 0.001308
        return t - (c0 + c1 * t + c2 * t * t) / (1 + d1 * t + d2 * t * t + d3 * t * t * t)

    # ── position CRUD ──────────────────────────────────────────────────────
    def add_position(
        self,
        symbol: str,
        quantity: float,
        price: float,
        sector: str = "",
        asset_class: str = "",
    ) -> PortfolioPosition:
        cost = quantity * price
        if cost > self.cash:
            raise ValueError(
                f"Insufficient cash: need {cost:.2f}, have {self.cash:.2f}"
            )

        if symbol in self.positions:
            pos = self.positions[symbol]
            total_qty = pos.quantity + quantity
            total_cost = pos.cost_basis + cost
            pos.avg_entry = total_cost / total_qty if total_qty else 0
            pos.quantity = total_qty
            pos.cost_basis = total_cost
            pos.tax_lots.append({
                "date": datetime.now().isoformat(),
                "quantity": quantity,
                "price": price,
                "cost": cost,
            })
        else:
            pos = PortfolioPosition(
                symbol=symbol,
                quantity=quantity,
                avg_entry=price,
                current_price=price,
                market_value=cost,
                unrealized_pnl=0.0,
                realized_pnl=0.0,
                weight=0.0,
                sector=sector,
                asset_class=asset_class,
                cost_basis=cost,
                tax_lots=[{
                    "date": datetime.now().isoformat(),
                    "quantity": quantity,
                    "price": price,
                    "cost": cost,
                }],
            )
            self.positions[symbol] = pos

        self.cash -= cost
        self._recalculate_weights()
        self._record_snapshot()
        return pos

    def remove_position(self, symbol: str) -> PortfolioPosition:
        if symbol not in self.positions:
            raise KeyError(f"Position {symbol} not found")
        pos = self.positions.pop(symbol)
        proceeds = pos.quantity * pos.current_price
        self.cash += proceeds
        self._recalculate_weights()
        self._record_snapshot()
        return pos

    def update_position(self, symbol: str, current_price: float) -> PortfolioPosition:
        if symbol not in self.positions:
            raise KeyError(f"Position {symbol} not found")
        pos = self.positions[symbol]
        pos.current_price = current_price
        pos.market_value = pos.quantity * current_price
        pos.unrealized_pnl = pos.market_value - pos.cost_basis
        self._recalculate_weights()
        return pos

    def get_position(self, symbol: str) -> Optional[PortfolioPosition]:
        return self.positions.get(symbol)

    def get_all_positions(self) -> List[PortfolioPosition]:
        return list(self.positions.values())

    # ── portfolio value ────────────────────────────────────────────────────
    def get_portfolio_value(self) -> float:
        positions_value = sum(
            p.quantity * p.current_price for p in self.positions.values()
        )
        return self.cash + positions_value

    # ── allocation ─────────────────────────────────────────────────────────
    def get_allocation(self) -> Dict[str, Any]:
        total = self.get_portfolio_value()
        if total == 0:
            return {"by_sector": {}, "by_asset_class": {}, "by_symbol": {}}

        by_sector: Dict[str, float] = {}
        by_asset_class: Dict[str, float] = {}
        by_symbol: Dict[str, float] = {}

        for sym, pos in self.positions.items():
            mv = pos.quantity * pos.current_price
            pct = mv / total
            by_symbol[sym] = pct
            sector = pos.sector or "unknown"
            by_sector[sector] = by_sector.get(sector, 0) + pct
            ac = pos.asset_class or "unknown"
            by_asset_class[ac] = by_asset_class.get(ac, 0) + pct

        by_symbol["cash"] = self.cash / total if total else 0

        return {
            "by_sector": by_sector,
            "by_asset_class": by_asset_class,
            "by_symbol": by_symbol,
        }

    # ── P&L summary ────────────────────────────────────────────────────────
    def get_pnl_summary(self) -> Dict[str, Any]:
        unrealized = sum(p.unrealized_pnl for p in self.positions.values())
        realized = self.total_realized_pnl
        dividends = sum(d.get("amount", 0) for d in self.dividend_history)
        total_pnl = unrealized + realized + dividends
        total_invested = self.initial_cash
        current_value = self.get_portfolio_value()
        return_pct = total_pnl / total_invested if total_invested else 0
        return {
            "unrealized_pnl": unrealized,
            "realized_pnl": realized,
            "dividend_income": dividends,
            "total_pnl": total_pnl,
            "return_pct": return_pct,
            "current_value": current_value,
            "initial_value": total_invested,
            "cash": self.cash,
            "invested": current_value - self.cash,
        }

    # ── performance metrics ────────────────────────────────────────────────
    def get_performance_metrics(
        self, lookback_days: int = 365
    ) -> PerformanceMetrics:
        daily_returns = self._get_daily_returns()
        if not daily_returns:
            return PerformanceMetrics()

        total_return = self._total_return()
        annual_return = (1 + total_return) ** (TRADING_DAYS_PER_YEAR / max(len(daily_returns), 1)) - 1

        # Sharpe
        excess = [r - 0.05 / TRADING_DAYS_PER_YEAR for r in daily_returns]
        sigma = self._std(excess)
        sharpe = (self._mean(excess) / sigma * math.sqrt(TRADING_DAYS_PER_YEAR)) if sigma else 0

        # Sortino
        downside = [min(r, 0) ** 2 for r in excess]
        dd = math.sqrt(sum(downside) / len(downside)) if downside else 0
        sortino = (self._mean(excess) / dd * math.sqrt(TRADING_DAYS_PER_YEAR)) if dd else 0

        # Max drawdown
        equity_curve = self._equity_curve_values()
        max_dd = self._calc_max_drawdown(equity_curve)

        # Trade-based metrics
        closed_trades = [t for t in self.trade_history if t.get("side") == "sell"]
        if closed_trades:
            pnls = [t.get("pnl", 0) for t in closed_trades]
            wins = [p for p in pnls if p > 0]
            losses = [abs(p) for p in pnls if p < 0]
            win_rate = len(wins) / len(pnls) if pnls else 0
            profit_factor = sum(wins) / sum(losses) if losses else float("inf")
            avg_trade = self._mean(pnls)
        else:
            win_rate = 0
            profit_factor = 0
            avg_trade = 0

        return PerformanceMetrics(
            total_return=total_return,
            annual_return=annual_return,
            sharpe=sharpe,
            sortino=sortino,
            max_drawdown=max_dd,
            win_rate=win_rate,
            profit_factor=profit_factor,
            avg_trade_pnl=avg_trade,
        )

    def _total_return(self) -> float:
        current = self.get_portfolio_value()
        return (current - self.initial_cash) / self.initial_cash if self.initial_cash else 0

    def _get_daily_returns(self) -> List[float]:
        if len(self.equity_history) < 2:
            return []
        returns = []
        for i in range(1, len(self.equity_history)):
            prev = self.equity_history[i - 1]["value"]
            curr = self.equity_history[i]["value"]
            returns.append((curr - prev) / prev if prev else 0)
        return returns

    def _equity_curve_values(self) -> List[float]:
        return [snap["value"] for snap in self.equity_history]

    @staticmethod
    def _calc_max_drawdown(curve: List[float]) -> float:
        if not curve or len(curve) < 2:
            return 0.0
        peak = curve[0]
        max_dd = 0.0
        for v in curve:
            if v > peak:
                peak = v
            dd = (peak - v) / peak if peak else 0
            if dd > max_dd:
                max_dd = dd
        return max_dd

    # ── rebalancing ────────────────────────────────────────────────────────
    def calculate_rebalancing(
        self, target_allocation: Dict[str, float]
    ) -> List[Dict[str, Any]]:
        total_value = self.get_portfolio_value()
        current_allocation = self.get_allocation()["by_symbol"]
        trades: List[Dict[str, Any]] = []

        all_symbols = set(list(target_allocation.keys()) + list(current_allocation.keys()))

        for symbol in all_symbols:
            target_pct = target_allocation.get(symbol, 0.0)
            current_pct = current_allocation.get(symbol, 0.0)
            diff_pct = target_pct - current_pct

            if abs(diff_pct) < 0.001:
                continue

            target_value = total_value * target_pct
            current_value = total_value * current_pct
            trade_value = target_value - current_value

            if symbol == "cash":
                continue

            price = 0.0
            if symbol in self.positions:
                price = self.positions[symbol].current_price
            if price <= 0:
                continue

            qty = trade_value / price

            trades.append({
                "symbol": symbol,
                "side": "buy" if qty > 0 else "sell",
                "quantity": abs(qty),
                "price": price,
                "trade_value": trade_value,
                "current_pct": current_pct,
                "target_pct": target_pct,
            })

        return trades

    # ── trade / dividend recording ─────────────────────────────────────────
    def record_trade(
        self,
        symbol: str,
        side: str,
        qty: float,
        price: float,
        commission: float = 0.0,
    ) -> Dict[str, Any]:
        pnl = 0.0
        trade_value = qty * price

        if side == "sell" and symbol in self.positions:
            pos = self.positions[symbol]
            sell_qty = min(qty, pos.quantity)
            pnl = (price - pos.avg_entry) * sell_qty - commission
            self.total_realized_pnl += pnl

            pos.quantity -= sell_qty
            if pos.quantity <= 0:
                del self.positions[symbol]
            else:
                pos.cost_basis = pos.quantity * pos.avg_entry
                pos.market_value = pos.quantity * pos.current_price
                pos.unrealized_pnl = pos.market_value - pos.cost_basis
            self.cash += trade_value - commission
        elif side == "buy":
            cost = trade_value + commission
            if cost > self.cash:
                raise ValueError(f"Insufficient cash: need {cost:.2f}, have {self.cash:.2f}")
            if symbol in self.positions:
                pos = self.positions[symbol]
                new_cost = pos.cost_basis + trade_value
                new_qty = pos.quantity + qty
                pos.avg_entry = new_cost / new_qty if new_qty else 0
                pos.quantity = new_qty
                pos.cost_basis = new_cost
                pos.market_value = pos.quantity * pos.current_price
                pos.unrealized_pnl = pos.market_value - pos.cost_basis
            else:
                self.positions[symbol] = PortfolioPosition(
                    symbol=symbol,
                    quantity=qty,
                    avg_entry=price,
                    current_price=price,
                    market_value=trade_value,
                    cost_basis=trade_value,
                )
            self.cash -= cost

        trade_record = {
            "timestamp": datetime.now().isoformat(),
            "symbol": symbol,
            "side": side,
            "quantity": qty,
            "price": price,
            "commission": commission,
            "trade_value": trade_value,
            "pnl": pnl,
        }
        self.trade_history.append(trade_record)
        self._recalculate_weights()
        self._record_snapshot()
        return trade_record

    def record_dividend(self, symbol: str, amount: float) -> Dict[str, Any]:
        record = {
            "timestamp": datetime.now().isoformat(),
            "symbol": symbol,
            "amount": amount,
        }
        self.dividend_history.append(record)
        self.cash += amount
        self._record_snapshot()
        return record

    def get_trade_history(self, limit: int = 100) -> List[Dict[str, Any]]:
        return self.trade_history[-limit:]

    # ── equity curve ───────────────────────────────────────────────────────
    def get_equity_curve(self) -> List[Dict[str, Any]]:
        return list(self.equity_history)

    # ── report ─────────────────────────────────────────────────────────────
    def generate_report(self) -> Dict[str, Any]:
        allocation = self.get_allocation()
        pnl = self.get_pnl_summary()
        perf = self.get_performance_metrics()
        return {
            "portfolio_value": self.get_portfolio_value(),
            "cash": self.cash,
            "num_positions": len(self.positions),
            "allocation": allocation,
            "pnl_summary": pnl,
            "performance": {
                "total_return": perf.total_return,
                "annual_return": perf.annual_return,
                "sharpe": perf.sharpe,
                "sortino": perf.sortino,
                "max_drawdown": perf.max_drawdown,
                "win_rate": perf.win_rate,
                "profit_factor": perf.profit_factor,
                "avg_trade_pnl": perf.avg_trade_pnl,
            },
            "diversification_score": self.diversification_score(),
            "sector_exposure": self.sector_exposure(),
            "asset_class_exposure": self.asset_class_exposure(),
            "positions": [
                {
                    "symbol": p.symbol,
                    "quantity": p.quantity,
                    "avg_entry": p.avg_entry,
                    "current_price": p.current_price,
                    "market_value": p.market_value,
                    "unrealized_pnl": p.unrealized_pnl,
                    "weight": p.weight,
                }
                for p in self.positions.values()
            ],
        }

    # ── diversification ────────────────────────────────────────────────────
    def diversification_score(self) -> float:
        if not self.positions:
            return 0.0
        alloc = self.get_allocation()["by_symbol"]
        weights = [v for k, v in alloc.items() if k != "cash"]
        if not weights:
            return 0.0

        # HHI-based: 1 - sum(w^2), scaled 0-100
        hhi = sum(w * w for w in weights)
        # max HHI = 1 (single asset), min HHI = 1/n
        n = len(weights)
        max_hhi = 1.0
        min_hhi = 1.0 / n if n else 1.0
        if max_hhi == min_hhi:
            return 100.0
        score = (1 - hhi) / (1 - min_hhi) * 100
        return max(0.0, min(100.0, score))

    # ── sector / asset class exposure ──────────────────────────────────────
    def sector_exposure(self) -> Dict[str, float]:
        total = self.get_portfolio_value()
        if total == 0:
            return {}
        exposure: Dict[str, float] = {}
        for pos in self.positions.values():
            sector = pos.sector or "unknown"
            exposure[sector] = exposure.get(sector, 0) + (pos.quantity * pos.current_price)
        return {k: v / total for k, v in exposure.items()}

    def asset_class_exposure(self) -> Dict[str, float]:
        total = self.get_portfolio_value()
        if total == 0:
            return {}
        exposure: Dict[str, float] = {}
        for pos in self.positions.values():
            ac = pos.asset_class or "unknown"
            exposure[ac] = exposure.get(ac, 0) + (pos.quantity * pos.current_price)
        return {k: v / total for k, v in exposure.items()}

    # ── tax lot / tax-loss harvesting ──────────────────────────────────────
    def calculate_cost_basis(self, symbol: str) -> Dict[str, Any]:
        if symbol not in self.positions:
            return {"symbol": symbol, "total_cost": 0, "cost_per_share": 0, "tax_lots": []}
        pos = self.positions[symbol]
        return {
            "symbol": symbol,
            "total_cost": pos.cost_basis,
            "cost_per_share": pos.avg_entry,
            "current_price": pos.current_price,
            "unrealized_pnl": pos.unrealized_pnl,
            "tax_lots": pos.tax_lots,
        }

    def tax_loss_harvesting(self) -> List[Dict[str, Any]]:
        suggestions: List[Dict[str, Any]] = []
        for symbol, pos in self.positions.items():
            if pos.unrealized_pnl < 0:
                loss_amount = abs(pos.unrealized_pnl)
                suggestions.append({
                    "symbol": symbol,
                    "action": "sell",
                    "quantity": pos.quantity,
                    "current_price": pos.current_price,
                    "unrealized_loss": loss_amount,
                    "cost_basis": pos.cost_basis,
                    "tax_savings_estimate": loss_amount * 0.37,
                    "reason": f"Harvest {loss_amount:.2f} in losses for tax deduction",
                })
        suggestions.sort(key=lambda x: x["unrealized_loss"], reverse=True)
        return suggestions

    # ── internal helpers ───────────────────────────────────────────────────
    def _recalculate_weights(self) -> None:
        total = self.get_portfolio_value()
        for pos in self.positions.values():
            mv = pos.quantity * pos.current_price
            pos.market_value = mv
            pos.unrealized_pnl = mv - pos.cost_basis
            pos.weight = mv / total if total else 0

    def _record_snapshot(self) -> None:
        total = self.get_portfolio_value()
        prev = self.equity_history[-1]["value"] if self.equity_history else total
        self.equity_history.append({
            "timestamp": datetime.now().isoformat(),
            "value": total,
            "daily_pnl": total - prev,
            "cash": self.cash,
        })
