"""Order Management System (OMS) for AI Trading Intelligence.

Production-grade OMS with realistic fill simulation, slippage modeling,
tiered commission schedules, bracket orders, trailing stops, and
comprehensive risk checks.
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/order_management.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import math
import uuid
from collections import defaultdict
from datetime import datetime, timezone
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum
from typing import Any, Optional

from pydantic import BaseModel, Field, field_validator


# ---------------------------------------------------------------------------
# Enums
# ---------------------------------------------------------------------------

# Purpose: Define the class `OrderType` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP = "STOP"
    STOP_LIMIT = "STOP_LIMIT"
    TRAILING_STOP = "TRAILING_STOP"
    ICEBERG = "ICEBERG"
    TWAP = "TWAP"
    VWAP = "VWAP"
    BRACKET = "BRACKET"
    OCO = "OCO"
    IOC = "IOC"
    FOK = "FOK"
    GTC = "GTC"
    DAY = "DAY"


# Purpose: Define the class `OrderSide` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OrderSide(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


# Purpose: Define the class `OrderStatus` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OrderStatus(str, Enum):
    PENDING = "PENDING"
    OPEN = "OPEN"
    PARTIAL_FILLED = "PARTIAL_FILLED"
    FILLED = "FILLED"
    CANCELLED = "CANCELLED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"


# Purpose: Define the class `TimeInForce` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TimeInForce(str, Enum):
    DAY = "DAY"
    GTC = "GTC"
    IOC = "IOC"
    FOK = "FOK"


# ---------------------------------------------------------------------------
# Data models
# ---------------------------------------------------------------------------

# Purpose: Define the class `Order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Order(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:16].upper())
    symbol: str
    side: OrderSide
    type: OrderType
    quantity: float
    price: Optional[float] = None
    stop_price: Optional[float] = None
    trail_amount: Optional[float] = None
    trail_percent: Optional[float] = None
    filled_quantity: float = 0.0
    avg_fill_price: float = 0.0
    commission: float = 0.0
    status: OrderStatus = OrderStatus.PENDING
    time_in_force: TimeInForce = TimeInForce.DAY
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    filled_at: Optional[datetime] = None
    parent_order_id: Optional[str] = None
    notes: str = ""

    @field_validator("quantity")
    @classmethod
    def _positive_qty(cls, v: float) -> float:
        if v <= 0:
            raise ValueError("quantity must be positive")
        return v

    @property
    def remaining_quantity(self) -> float:
        return self.quantity - self.filled_quantity

    @property
    def is_active(self) -> bool:
        return self.status in (
            OrderStatus.PENDING,
            OrderStatus.OPEN,
            OrderStatus.PARTIAL_FILLED,
        )


# Purpose: Define the class `Fill` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Fill(BaseModel):
    id: str = Field(default_factory=lambda: uuid.uuid4().hex[:12].upper())
    order_id: str
    symbol: str
    side: OrderSide
    quantity: float
    price: float
    commission: float
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


# Purpose: Define the class `Position` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Position(BaseModel):
    symbol: str
    quantity: float = 0.0
    avg_entry: float = 0.0
    market_value: float = 0.0
    unrealized_pnl: float = 0.0
    realized_pnl: float = 0.0

    @property
    def side(self) -> OrderSide:
        return OrderSide.BUY if self.quantity >= 0 else OrderSide.SELL

    @property
    def abs_quantity(self) -> float:
        return abs(self.quantity)

    @property
    def margin_used(self) -> float:
        return abs(self.market_value) * 0.5


# ---------------------------------------------------------------------------
# Slippage model
# ---------------------------------------------------------------------------

# Purpose: Define the class `SlippageModel` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SlippageModel:
    """Realistic slippage model based on order size and market conditions."""

    def __init__(
        self,
        base_bps: float = 0.5,
        impact_coefficient: float = 0.1,
        volatility_scale: float = 1.0,
        random_seed: Optional[int] = None,
    ) -> None:
        self.base_bps = base_bps
        self.impact_coefficient = impact_coefficient
        self.volatility_scale = volatility_scale
        self._rng_seed = random_seed
        self._counter = 0

    def _pseudo_random(self) -> float:
        """Deterministic pseudo-random for reproducibility when seeded."""
        self._counter += 1
        x = math.sin(self._rng_seed + self._counter) * 43758.5453
        return x - math.floor(x)

    def calculate(
        self,
        price: float,
        quantity: float,
        side: OrderSide,
        avg_volume: float = 1_000_000.0,
    ) -> float:
        """Return the slippage-adjusted price."""
        if self._rng_seed is not None:
            rand = self._pseudo_random()
        else:
            import random
            rand = random.random()

        base_slip = self.base_bps / 10_000.0
        participation = quantity / avg_volume if avg_volume > 0 else 0.0
        impact = self.impact_coefficient * participation
        noise = (rand - 0.5) * 0.3 * base_slip * self.volatility_scale

        total_slip = base_slip + impact + noise

        if side == OrderSide.BUY:
            return price * (1.0 + total_slip)
        return price * (1.0 - total_slip)


# ---------------------------------------------------------------------------
# Commission schedule
# ---------------------------------------------------------------------------

# Purpose: Define the class `CommissionSchedule` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CommissionSchedule:
    """Tiered commission schedule.

    Tiers are based on trailing-30-day notional volume.
    """

    # (min_notional_30d, maker_bps, taker_bps)
    TIERS: list[tuple[float, float, float]] = [
        (0, 10.0, 12.0),
        (100_000, 8.0, 10.0),
        (1_000_000, 6.0, 8.0),
        (10_000_000, 4.0, 6.0),
        (50_000_000, 2.0, 4.0),
        (100_000_000, 1.0, 2.0),
    ]

    def __init__(self) -> None:
        self.notional_30d: float = 0.0
        self._fills: list[Fill] = []

    def record_fill(self, fill: Fill) -> None:
        self._fills.append(fill)
        cutoff = datetime.now(timezone.utc).timestamp() - 30 * 86400
        self.notional_30d = sum(
            f.quantity * f.price
            for f in self._fills
            if f.timestamp.timestamp() >= cutoff
        )

    def maker_bps(self) -> float:
        bps = self.TIERS[0][1]
        for min_notional, maker, _ in reversed(self.TIERS):
            if self.notional_30d >= min_notional:
                bps = maker
                break
        return bps

    def taker_bps(self) -> float:
        bps = self.TIERS[0][2]
        for min_notional, _, taker in reversed(self.TIERS):
            if self.notional_30d >= min_notional:
                bps = taker
                break
        return bps

    def calculate(self, notional: float, is_maker: bool = False) -> float:
        bps = self.maker_bps() if is_maker else self.taker_bps()
        commission = notional * bps / 10_000.0
        return max(commission, 0.01)


# ---------------------------------------------------------------------------
# Order Management System
# ---------------------------------------------------------------------------

# Purpose: Define the class `OrderManagementSystem` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class OrderManagementSystem:
    """Full-featured order management system.

    Manages orders, fills, positions, risk limits, bracket orders,
    trailing stops, and execution quality analytics.
    """

    def __init__(
        self,
        commission_schedule: Optional[CommissionSchedule] = None,
        slippage_model: Optional[SlippageModel] = None,
        risk_config: Optional[dict[str, Any]] = None,
    ) -> None:
        self._orders: dict[str, Order] = {}
        self._fills: list[Fill] = []
        self._positions: dict[str, Position] = {}
        self._order_history: dict[str, list[Order]] = defaultdict(list)

        self.commission = commission_schedule or CommissionSchedule()
        self.slippage = slippage_model or SlippageModel()

        default_risk: dict[str, Any] = {
            "max_order_value": 500_000.0,
            "max_position_value": 1_000_000.0,
            "max_open_orders": 200,
            "max_daily_notional": 10_000_000.0,
            "max_order_quantity": 100_000.0,
            "min_price": 0.0001,
            "max_price": 10_000_000.0,
            "max_slippage_bps": 50.0,
            "blacklisted_symbols": set[str](),
        }
        if risk_config:
            default_risk.update(risk_config)
        self._risk_config = default_risk

        self._daily_notional: float = 0.0
        self._last_reset_date: str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        self._market_prices: dict[str, float] = {}
        self._avg_volumes: dict[str, float] = {}

    # ------------------------------------------------------------------
    # Market data helpers
    # ------------------------------------------------------------------

    def set_market_price(self, symbol: str, price: float) -> None:
        self._market_prices[symbol] = price

    def set_avg_volume(self, symbol: str, volume: float) -> None:
        self._avg_volumes[symbol] = volume

    def get_market_price(self, symbol: str) -> Optional[float]:
        return self._market_prices.get(symbol)

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _now(self) -> datetime:
        return datetime.now(timezone.utc)

    def _reset_daily_if_needed(self) -> None:
        today = self._now().strftime("%Y-%m-%d")
        if today != self._last_reset_date:
            self._daily_notional = 0.0
            self._last_reset_date = today

    def _record_order_snapshot(self, order: Order) -> None:
        snapshot = order.model_copy(deep=True)
        self._order_history[order.id].append(snapshot)

    # ------------------------------------------------------------------
    # Risk checks
    # ------------------------------------------------------------------

    def _check_risk_limits(self, order: Order) -> list[str]:
        """Pre-trade risk validation. Returns a list of violation strings."""
        violations: list[str] = []
        cfg = self._risk_config
        self._reset_daily_if_needed()

        if order.symbol in cfg.get("blacklisted_symbols", set()):
            violations.append(f"Symbol {order.symbol} is blacklisted")

        if order.quantity > cfg["max_order_quantity"]:
            violations.append(
                f"Order quantity {order.quantity} exceeds max {cfg['max_order_quantity']}"
            )

        mkt_price = self._market_prices.get(order.symbol)
        if mkt_price and order.quantity * mkt_price > cfg["max_order_value"]:
            violations.append(
                f"Order value {order.quantity * mkt_price:.2f} exceeds max {cfg['max_order_value']:.2f}"
            )

        open_count = sum(1 for o in self._orders.values() if o.is_active)
        if open_count >= cfg["max_open_orders"]:
            violations.append(
                f"Open order count {open_count} exceeds max {cfg['max_open_orders']}"
            )

        if self._daily_notional + order.quantity * (order.price or mkt_price or 0) > cfg["max_daily_notional"]:
            violations.append(
                f"Daily notional {self._daily_notional:.2f} + new order would exceed max {cfg['max_daily_notional']:.2f}"
            )

        if order.price is not None and order.price < cfg["min_price"]:
            violations.append(f"Price {order.price} below minimum {cfg['min_price']}")
        if order.price is not None and order.price > cfg["max_price"]:
            violations.append(f"Price {order.price} above maximum {cfg['max_price']}")

        existing_pos = self._positions.get(order.symbol)
        if existing_pos and mkt_price:
            current_value = abs(existing_pos.quantity) * mkt_price
            if current_value > cfg["max_position_value"]:
                violations.append(
                    f"Existing position value {current_value:.2f} exceeds max {cfg['max_position_value']:.2f}"
                )

        if order.type in (OrderType.STOP, OrderType.STOP_LIMIT) and order.stop_price is not None:
            if order.side == OrderSide.BUY and mkt_price and order.stop_price < mkt_price:
                violations.append(
                    f"BUY stop price {order.stop_price} below market {mkt_price}"
                )
            if order.side == OrderSide.SELL and mkt_price and order.stop_price > mkt_price:
                violations.append(
                    f"SELL stop price {order.stop_price} above market {mkt_price}"
                )

        if order.type == OrderType.LIMIT and order.price is not None and mkt_price:
            if order.side == OrderSide.BUY and order.price > mkt_price * 1.1:
                violations.append(
                    f"BUY limit price {order.price} more than 10% above market {mkt_price}"
                )
            if order.side == OrderSide.SELL and order.price < mkt_price * 0.9:
                violations.append(
                    f"SELL limit price {order.price} more than 10% below market {mkt_price}"
                )

        return violations

    # ------------------------------------------------------------------
    # Commission
    # ------------------------------------------------------------------

    def _calculate_commission(self, order: Order, price: float, qty: float) -> float:
        notional = price * qty
        is_maker = order.type in (OrderType.LIMIT, OrderType.ICEBERG, OrderType.OCO)
        return self.commission.calculate(notional, is_maker=is_maker)

    # ------------------------------------------------------------------
    # Fill simulation
    # ------------------------------------------------------------------

    def _simulate_fill(self, order: Order) -> Fill:
        """Simulate a realistic fill with slippage and commission."""
        ref_price = order.price or self._market_prices.get(order.symbol, 0.0)
        if ref_price <= 0:
            ref_price = 100.0

        avg_vol = self._avg_volumes.get(order.symbol, 1_000_000.0)

        if order.type == OrderType.MARKET:
            fill_price = self.slippage.calculate(
                ref_price, order.remaining_quantity, order.side, avg_vol
            )
        elif order.type == OrderType.STOP:
            slip = self.slippage.calculate(
                ref_price, order.remaining_quantity, order.side, avg_vol
            )
            fill_price = slip
        elif order.type in (OrderType.LIMIT, OrderType.STOP_LIMIT):
            if order.side == OrderSide.BUY:
                fill_price = min(ref_price, order.price or ref_price)
            else:
                fill_price = max(ref_price, order.price or ref_price)
        else:
            fill_price = self.slippage.calculate(
                ref_price, order.remaining_quantity, order.side, avg_vol
            )

        qty_to_fill = order.remaining_quantity
        commission = self._calculate_commission(order, fill_price, qty_to_fill)

        fill = Fill(
            order_id=order.id,
            symbol=order.symbol,
            side=order.side,
            quantity=qty_to_fill,
            price=round(fill_price, 6),
            commission=round(commission, 6),
        )

        order.filled_quantity += qty_to_fill
        total_cost = order.avg_fill_price * (order.filled_quantity - qty_to_fill) + fill_price * qty_to_fill
        order.avg_fill_price = total_cost / order.filled_quantity if order.filled_quantity > 0 else 0.0
        order.commission += commission
        order.status = OrderStatus.FILLED
        order.filled_at = self._now()
        order.updated_at = self._now()

        self._fills.append(fill)
        self.commission.record_fill(fill)

        self._daily_notional += fill_price * qty_to_fill

        self._update_position(order.symbol, order.side, qty_to_fill, fill_price)

        self._record_order_snapshot(order)

        return fill

    def _simulate_partial_fill(self, order: Order, fraction: float) -> Fill:
        """Simulate a partial fill with a given fraction (0..1)."""
        fraction = max(0.01, min(fraction, 1.0))
        fill_qty = order.remaining_quantity * fraction
        fill_qty = round(fill_qty, 6)

        ref_price = order.price or self._market_prices.get(order.symbol, 100.0)
        avg_vol = self._avg_volumes.get(order.symbol, 1_000_000.0)
        fill_price = self.slippage.calculate(ref_price, fill_qty, order.side, avg_vol)

        commission = self._calculate_commission(order, fill_price, fill_qty)

        fill = Fill(
            order_id=order.id,
            symbol=order.symbol,
            side=order.side,
            quantity=fill_qty,
            price=round(fill_price, 6),
            commission=round(commission, 6),
        )

        old_filled = order.filled_quantity
        order.filled_quantity += fill_qty
        total_cost = order.avg_fill_price * old_filled + fill_price * fill_qty
        order.avg_fill_price = total_cost / order.filled_quantity if order.filled_quantity > 0 else 0.0
        order.commission += commission

        if order.filled_quantity >= order.quantity - 1e-9:
            order.status = OrderStatus.FILLED
            order.filled_at = self._now()
        else:
            order.status = OrderStatus.PARTIAL_FILLED

        order.updated_at = self._now()
        self._fills.append(fill)
        self.commission.record_fill(fill)
        self._daily_notional += fill_price * fill_qty
        self._update_position(order.symbol, order.side, fill_qty, fill_price)
        self._record_order_snapshot(order)

        return fill

    # ------------------------------------------------------------------
    # Position management
    # ------------------------------------------------------------------

    def _update_position(
        self, symbol: str, side: OrderSide, quantity: float, price: float
    ) -> None:
        pos = self._positions.get(symbol)
        if pos is None:
            pos = Position(symbol=symbol)
            self._positions[symbol] = pos

        if side == OrderSide.BUY:
            if pos.quantity >= 0:
                new_qty = pos.quantity + quantity
                pos.avg_entry = (
                    (pos.avg_entry * pos.quantity + price * quantity) / new_qty
                    if new_qty != 0
                    else 0.0
                )
                pos.quantity = new_qty
            else:
                realized = min(quantity, abs(pos.quantity)) * (price - pos.avg_entry)
                pos.realized_pnl += realized if pos.quantity < 0 else -realized
                pos.quantity += quantity
                if pos.quantity > 0:
                    pos.avg_entry = price
        else:
            if pos.quantity <= 0:
                new_qty = pos.quantity - quantity
                pos.avg_entry = (
                    (pos.avg_entry * abs(pos.quantity) + price * quantity)
                    / abs(new_qty)
                    if new_qty != 0
                    else 0.0
                )
                pos.quantity = new_qty
            else:
                realized = min(quantity, pos.quantity) * (price - pos.avg_entry)
                pos.realized_pnl += realized
                pos.quantity -= quantity
                if pos.quantity < 0:
                    pos.avg_entry = price

        mkt = self._market_prices.get(symbol, price)
        pos.market_value = pos.quantity * mkt
        if pos.quantity >= 0:
            pos.unrealized_pnl = (mkt - pos.avg_entry) * pos.quantity
        else:
            pos.unrealized_pnl = (pos.avg_entry - mkt) * abs(pos.quantity)

    # ------------------------------------------------------------------
    # Public API — Order lifecycle
    # ------------------------------------------------------------------

    def place_order(
        self,
        symbol: str,
        side: OrderSide,
        order_type: OrderType,
        quantity: float,
        price: Optional[float] = None,
        stop_price: Optional[float] = None,
        trail_amount: Optional[float] = None,
        trail_percent: Optional[float] = None,
        time_in_force: TimeInForce = TimeInForce.DAY,
        notes: str = "",
    ) -> Order:
        """Place a new order after validation and risk checks."""
        order = Order(
            symbol=symbol.upper(),
            side=side,
            type=order_type,
            quantity=quantity,
            price=price,
            stop_price=stop_price,
            trail_amount=trail_amount,
            trail_percent=trail_percent,
            time_in_force=time_in_force,
            notes=notes,
        )

        violations = self._check_risk_limits(order)
        if violations:
            order.status = OrderStatus.REJECTED
            order.notes = "Risk violations: " + "; ".join(violations)
            order.updated_at = self._now()
            self._orders[order.id] = order
            self._record_order_snapshot(order)
            return order

        if order_type in (OrderType.MARKET,):
            self._simulate_fill(order)
        else:
            order.status = OrderStatus.OPEN
            order.updated_at = self._now()
            self._orders[order.id] = order
            self._record_order_snapshot(order)

            if order.type == OrderType.STOP:
                order.status = OrderStatus.OPEN
            elif order.type == OrderType.TRAILING_STOP:
                order.status = OrderStatus.OPEN

        self._orders[order.id] = order
        return order

    def modify_order(self, order_id: str, changes: dict[str, Any]) -> Order:
        """Modify an existing open order.  Only open/pending orders can be modified."""
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError(f"Order {order_id} not found")
        if not order.is_active:
            raise ValueError(f"Order {order_id} is not active (status={order.status})")

        allowed_fields = {
            "quantity",
            "price",
            "stop_price",
            "trail_amount",
            "trail_percent",
            "time_in_force",
            "notes",
        }

        for key, value in changes.items():
            if key not in allowed_fields:
                raise ValueError(f"Field '{key}' is not modifiable")
            setattr(order, key, value)

        if "quantity" in changes and order.quantity <= 0:
            raise ValueError("quantity must be positive after modification")

        order.updated_at = self._now()
        self._record_order_snapshot(order)
        return order

    def cancel_order(self, order_id: str) -> Order:
        """Cancel an active order by ID."""
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError(f"Order {order_id} not found")
        if not order.is_active:
            raise ValueError(f"Order {order_id} is not active (status={order.status})")

        order.status = OrderStatus.CANCELLED
        order.updated_at = self._now()
        self._record_order_snapshot(order)
        return order

    def cancel_all_orders(self, symbol: Optional[str] = None) -> list[Order]:
        """Cancel all active orders, optionally filtered by symbol."""
        cancelled: list[Order] = []
        for order in list(self._orders.values()):
            if not order.is_active:
                continue
            if symbol and order.symbol != symbol.upper():
                continue
            order.status = OrderStatus.CANCELLED
            order.updated_at = self._now()
            self._record_order_snapshot(order)
            cancelled.append(order)
        return cancelled

    # ------------------------------------------------------------------
    # Order queries
    # ------------------------------------------------------------------

    def get_order(self, order_id: str) -> Order:
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError(f"Order {order_id} not found")
        return order

    def get_orders(
        self,
        symbol: Optional[str] = None,
        status: Optional[OrderStatus] = None,
        side: Optional[OrderSide] = None,
        limit: int = 100,
    ) -> list[Order]:
        results = list(self._orders.values())
        if symbol:
            results = [o for o in results if o.symbol == symbol.upper()]
        if status:
            results = [o for o in results if o.status == status]
        if side:
            results = [o for o in results if o.side == side]
        results.sort(key=lambda o: o.created_at, reverse=True)
        return results[:limit]

    def get_open_orders(self, symbol: Optional[str] = None) -> list[Order]:
        return [
            o
            for o in self._orders.values()
            if o.is_active and (symbol is None or o.symbol == symbol.upper())
        ]

    def get_order_history(self, order_id: str) -> list[Order]:
        snapshots = self._order_history.get(order_id, [])
        return list(snapshots)

    # ------------------------------------------------------------------
    # Fill queries
    # ------------------------------------------------------------------

    def get_fills(
        self,
        order_id: Optional[str] = None,
        symbol: Optional[str] = None,
        limit: int = 100,
    ) -> list[Fill]:
        results = list(self._fills)
        if order_id:
            results = [f for f in results if f.order_id == order_id]
        if symbol:
            results = [f for f in results if f.symbol == symbol.upper()]
        results.sort(key=lambda f: f.timestamp, reverse=True)
        return results[:limit]

    # ------------------------------------------------------------------
    # Position queries
    # ------------------------------------------------------------------

    def get_position(self, symbol: str) -> Position:
        pos = self._positions.get(symbol.upper())
        if pos is None:
            return Position(symbol=symbol.upper())
        return pos

    def get_positions(self, include_zero: bool = False) -> list[Position]:
        positions = list(self._positions.values())
        if not include_zero:
            positions = [p for p in positions if p.quantity != 0]
        return positions

    def get_positions_summary(self) -> dict[str, Any]:
        positions = self.get_positions(include_zero=False)
        total_market_value = sum(abs(p.market_value) for p in positions)
        total_unrealized = sum(p.unrealized_pnl for p in positions)
        total_realized = sum(p.realized_pnl for p in positions)
        total_margin = sum(p.margin_used for p in positions)

        long_positions = [p for p in positions if p.quantity > 0]
        short_positions = [p for p in positions if p.quantity < 0]

        return {
            "total_positions": len(positions),
            "total_market_value": round(total_market_value, 2),
            "total_unrealized_pnl": round(total_unrealized, 2),
            "total_realized_pnl": round(total_realized, 2),
            "total_pnl": round(total_unrealized + total_realized, 2),
            "total_margin_used": round(total_margin, 2),
            "long_count": len(long_positions),
            "short_count": len(short_positions),
            "positions": [p.model_dump() for p in positions],
        }

    # ------------------------------------------------------------------
    # PnL
    # ------------------------------------------------------------------

    def get_pnl_summary(self) -> dict[str, Any]:
        positions = self.get_positions(include_zero=False)
        total_unrealized = sum(p.unrealized_pnl for p in positions)
        total_realized = sum(p.realized_pnl for p in positions)
        total_commission = sum(f.commission for f in self._fills)

        winning_trades = 0
        losing_trades = 0
        gross_profit = 0.0
        gross_loss = 0.0

        fill_by_order: dict[str, list[Fill]] = defaultdict(list)
        for f in self._fills:
            fill_by_order[f.order_id].append(f)

        order_map = self._orders
        for oid, fills in fill_by_order.items():
            order = order_map.get(oid)
            if order is None:
                continue
            fills.sort(key=lambda x: x.timestamp)
            net_pnl = 0.0
            for f in fills:
                if f.side == OrderSide.BUY:
                    net_pnl -= f.price * f.quantity
                else:
                    net_pnl += f.price * f.quantity
            net_pnl -= order.commission
            if net_pnl > 0:
                winning_trades += 1
                gross_profit += net_pnl
            elif net_pnl < 0:
                losing_trades += 1
                gross_loss += abs(net_pnl)

        total_trades = winning_trades + losing_trades
        win_rate = (winning_trades / total_trades * 100) if total_trades > 0 else 0.0
        profit_factor = (gross_profit / gross_loss) if gross_loss > 0 else float("inf")

        return {
            "total_unrealized_pnl": round(total_unrealized, 2),
            "total_realized_pnl": round(total_realized, 2),
            "total_pnl": round(total_unrealized + total_realized, 2),
            "total_commission": round(total_commission, 2),
            "net_pnl_after_commission": round(total_unrealized + total_realized - total_commission, 2),
            "winning_trades": winning_trades,
            "losing_trades": losing_trades,
            "win_rate_pct": round(win_rate, 2),
            "gross_profit": round(gross_profit, 2),
            "gross_loss": round(gross_loss, 2),
            "profit_factor": round(profit_factor, 4) if profit_factor != float("inf") else "inf",
            "total_trades": total_trades,
            "total_fills": len(self._fills),
        }

    # ------------------------------------------------------------------
    # Bracket order
    # ------------------------------------------------------------------

    def place_bracket_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        entry_price: Optional[float] = None,
        take_profit_price: Optional[float] = None,
        stop_loss_price: Optional[float] = None,
    ) -> dict[str, Order]:
        """Place a bracket order: entry + take-profit + stop-loss.

        Returns a dict with keys 'entry', 'take_profit', 'stop_loss'.
        """
        entry_type = OrderType.MARKET if entry_price is None else OrderType.LIMIT

        entry = self.place_order(
            symbol=symbol,
            side=side,
            order_type=entry_type,
            quantity=quantity,
            price=entry_price,
            time_in_force=TimeInForce.GTC,
            notes="Bracket entry",
        )

        if entry.status == OrderStatus.REJECTED:
            return {"entry": entry, "take_profit": None, "stop_loss": None}

        if entry.status != OrderStatus.FILLED:
            entry.status = OrderStatus.OPEN
            self._record_order_snapshot(entry)

        exit_side = OrderSide.SELL if side == OrderSide.BUY else OrderSide.BUY

        tp_order: Optional[Order] = None
        sl_order: Optional[Order] = None

        if take_profit_price is not None:
            tp_order = self.place_order(
                symbol=symbol,
                side=exit_side,
                order_type=OrderType.LIMIT,
                quantity=quantity,
                price=take_profit_price,
                time_in_force=TimeInForce.GTC,
                notes=f"Bracket TP for {entry.id}",
            )
            tp_order.parent_order_id = entry.id
            self._record_order_snapshot(tp_order)

        if stop_loss_price is not None:
            sl_type = OrderType.STOP_LIMIT if entry_price else OrderType.STOP
            sl_order = self.place_order(
                symbol=symbol,
                side=exit_side,
                order_type=sl_type,
                quantity=quantity,
                price=stop_loss_price if sl_type == OrderType.STOP_LIMIT else None,
                stop_price=stop_loss_price,
                time_in_force=TimeInForce.GTC,
                notes=f"Bracket SL for {entry.id}",
            )
            sl_order.parent_order_id = entry.id
            self._record_order_snapshot(sl_order)

        return {"entry": entry, "take_profit": tp_order, "stop_loss": sl_order}

    # ------------------------------------------------------------------
    # Trailing stop
    # ------------------------------------------------------------------

    def place_trailing_stop(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        trail_amount: Optional[float] = None,
        trail_percent: Optional[float] = None,
    ) -> Order:
        """Place a trailing stop order."""
        if trail_amount is None and trail_percent is None:
            raise ValueError("Either trail_amount or trail_percent must be provided")

        mkt = self._market_prices.get(symbol)
        if mkt is None:
            raise ValueError(f"No market price available for {symbol}")

        if side == OrderSide.SELL:
            if trail_percent:
                stop = mkt * (1 - trail_percent / 100.0)
            else:
                stop = mkt - (trail_amount or 0)
        else:
            if trail_percent:
                stop = mkt * (1 + trail_percent / 100.0)
            else:
                stop = mkt + (trail_amount or 0)

        order = self.place_order(
            symbol=symbol,
            side=side,
            order_type=OrderType.TRAILING_STOP,
            quantity=quantity,
            stop_price=round(stop, 6),
            trail_amount=trail_amount,
            trail_percent=trail_percent,
            time_in_force=TimeInForce.GTC,
            notes=f"Trailing stop trail={'%' if trail_percent else '$'}"
            + (str(trail_percent or trail_amount)),
        )
        return order

    def update_trailing_stops(self) -> list[Order]:
        """Evaluate and update trailing stop orders based on current prices."""
        updated: list[Order] = []
        for order in list(self._orders.values()):
            if not order.is_active or order.type != OrderType.TRAILING_STOP:
                continue

            mkt = self._market_prices.get(order.symbol)
            if mkt is None:
                continue

            new_stop: Optional[float] = None

            if order.side == OrderSide.SELL:
                if order.trail_percent:
                    new_stop = mkt * (1 - order.trail_percent / 100.0)
                elif order.trail_amount:
                    new_stop = mkt - order.trail_amount

                if new_stop is not None and order.stop_price is not None and new_stop > order.stop_price:
                    order.stop_price = round(new_stop, 6)
                    order.updated_at = self._now()
                    updated.append(order)

            else:
                if order.trail_percent:
                    new_stop = mkt * (1 + order.trail_percent / 100.0)
                elif order.trail_amount:
                    new_stop = mkt + order.trail_amount

                if new_stop is not None and order.stop_price is not None and new_stop < order.stop_price:
                    order.stop_price = round(new_stop, 6)
                    order.updated_at = self._now()
                    updated.append(order)

        return updated

    # ------------------------------------------------------------------
    # OCO orders
    # ------------------------------------------------------------------

    def place_oco_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,
        limit_price: float,
        stop_price: float,
    ) -> dict[str, Order]:
        """Place an OCO (One-Cancels-Other) pair."""
        limit_order = self.place_order(
            symbol=symbol,
            side=side,
            order_type=OrderType.LIMIT,
            quantity=quantity,
            price=limit_price,
            time_in_force=TimeInForce.GTC,
            notes="OCO leg 1 - limit",
        )

        stop_order = self.place_order(
            symbol=symbol,
            side=side,
            order_type=OrderType.STOP,
            quantity=quantity,
            stop_price=stop_price,
            time_in_force=TimeInForce.GTC,
            notes=f"OCO leg 2 - stop (linked to {limit_order.id})",
        )

        limit_order.notes = f"OCO pair with {stop_order.id}"
        stop_order.parent_order_id = limit_order.id
        self._record_order_snapshot(limit_order)
        self._record_order_snapshot(stop_order)

        return {"limit": limit_order, "stop": stop_order}

    # ------------------------------------------------------------------
    # Execution quality
    # ------------------------------------------------------------------

    def get_execution_quality(self, order_id: str) -> dict[str, Any]:
        """Analyze execution quality / slippage for a filled order."""
        order = self._orders.get(order_id)
        if order is None:
            raise ValueError(f"Order {order_id} not found")

        fills = [f for f in self._fills if f.order_id == order_id]
        if not fills:
            return {"order_id": order_id, "error": "No fills found"}

        fills.sort(key=lambda f: f.timestamp)
        expected_price = order.price or self._market_prices.get(order.symbol, fills[0].price)

        total_qty = sum(f.quantity for f in fills)
        total_notional = sum(f.quantity * f.price for f in fills)
        avg_fill = total_notional / total_qty if total_qty > 0 else 0.0

        slippage_per_fill: list[float] = []
        for f in fills:
            if order.side == OrderSide.BUY:
                slip = f.price - expected_price
            else:
                slip = expected_price - f.price
            slippage_per_fill.append(slip)

        total_slippage = sum(slippage_per_fill)
        avg_slippage = total_slippage / len(slippage_per_fill) if slippage_per_fill else 0.0
        max_slippage = max(slippage_per_fill) if slippage_per_fill else 0.0
        min_slippage = min(slippage_per_fill) if slippage_per_fill else 0.0

        slippage_bps = (avg_slippage / expected_price * 10_000) if expected_price > 0 else 0.0

        fill_times = [f.timestamp.timestamp() for f in fills]
        time_to_fill = fill_times[-1] - fill_times[0] if len(fill_times) > 1 else 0.0

        fill_rate = total_qty / order.quantity if order.quantity > 0 else 0.0

        return {
            "order_id": order_id,
            "symbol": order.symbol,
            "side": order.side.value,
            "order_quantity": order.quantity,
            "filled_quantity": total_qty,
            "fill_rate": round(fill_rate, 4),
            "expected_price": round(expected_price, 6),
            "avg_fill_price": round(avg_fill, 6),
            "total_commission": round(order.commission, 6),
            "slippage": {
                "total": round(total_slippage, 6),
                "average": round(avg_slippage, 6),
                "average_bps": round(slippage_bps, 2),
                "max": round(max_slippage, 6),
                "min": round(min_slippage, 6),
            },
            "timing": {
                "time_to_fill_seconds": round(time_to_fill, 3),
                "num_fills": len(fills),
            },
            "fill_details": [f.model_dump() for f in fills],
        }

    # ------------------------------------------------------------------
    # Statistics
    # ------------------------------------------------------------------

    def get_statistics(self) -> dict[str, Any]:
        """Comprehensive execution and activity statistics."""
        total_orders = len(self._orders)
        if total_orders == 0:
            return {
                "total_orders": 0,
                "status_breakdown": {},
                "fill_rate": 0.0,
                "avg_slippage_bps": 0.0,
                "total_commission": 0.0,
                "total_volume": 0.0,
                "total_fills": 0,
            }

        status_counts: dict[str, int] = defaultdict(int)
        for o in self._orders.values():
            status_counts[o.status.value] += 1

        filled_orders = [o for o in self._orders.values() if o.status == OrderStatus.FILLED]
        partial_orders = [o for o in self._orders.values() if o.status == OrderStatus.PARTIAL_FILLED]
        active_orders = [o for o in self._orders.values() if o.is_active]

        fill_rate = (
            (len(filled_orders) + len(partial_orders) * 0.5) / total_orders
            if total_orders > 0
            else 0.0
        )

        slippages_bps: list[float] = []
        for o in filled_orders:
            fills = [f for f in self._fills if f.order_id == o.id]
            ref = o.price or self._market_prices.get(o.symbol, 0)
            if ref > 0 and fills:
                avg_f = sum(f.price * f.quantity for f in fills) / sum(f.quantity for f in fills)
                slip = (avg_f - ref) / ref * 10_000 if o.side == OrderSide.BUY else (ref - avg_f) / ref * 10_000
                slippages_bps.append(slip)

        avg_slippage = sum(slippages_bps) / len(slippages_bps) if slippages_bps else 0.0

        total_commission = sum(f.commission for f in self._fills)
        total_volume = sum(f.quantity * f.price for f in self._fills)

        buy_volume = sum(f.quantity * f.price for f in self._fills if f.side == OrderSide.BUY)
        sell_volume = sum(f.quantity * f.price for f in self._fills if f.side == OrderSide.SELL)

        avg_fill_size = total_volume / len(self._fills) if self._fills else 0.0

        symbols_traded = list({f.symbol for f in self._fills})

        daily_fill_times: dict[str, int] = defaultdict(int)
        for f in self._fills:
            day = f.timestamp.strftime("%Y-%m-%d")
            daily_fill_times[day] += 1

        return {
            "total_orders": total_orders,
            "status_breakdown": dict(status_counts),
            "active_orders": len(active_orders),
            "filled_orders": len(filled_orders),
            "partial_orders": len(partial_orders),
            "cancelled_orders": status_counts.get("CANCELLED", 0),
            "rejected_orders": status_counts.get("REJECTED", 0),
            "fill_rate": round(fill_rate, 4),
            "total_fills": len(self._fills),
            "total_volume": round(total_volume, 2),
            "avg_fill_size": round(avg_fill_size, 2),
            "buy_volume": round(buy_volume, 2),
            "sell_volume": round(sell_volume, 2),
            "total_commission": round(total_commission, 2),
            "avg_slippage_bps": round(avg_slippage, 2),
            "slippage_details": {
                "min_bps": round(min(slippages_bps), 2) if slippages_bps else 0.0,
                "max_bps": round(max(slippages_bps), 2) if slippages_bps else 0.0,
                "median_bps": round(
                    sorted(slippages_bps)[len(slippages_bps) // 2], 2
                )
                if slippages_bps
                else 0.0,
            },
            "symbols_traded": symbols_traded,
            "total_positions": len(self.get_positions()),
            "daily_fill_counts": dict(daily_fill_times),
            "commission_tier": {
                "notional_30d": round(self.commission.notional_30d, 2),
                "maker_bps": self.commission.maker_bps(),
                "taker_bps": self.commission.taker_bps(),
            },
        }

    # ------------------------------------------------------------------
    # Stop/trigger evaluation
    # ------------------------------------------------------------------

    def evaluate_pending_orders(self) -> list[Order]:
        """Evaluate open stop and trailing-stop orders against current prices."""
        triggered: list[Order] = []

        for order in list(self._orders.values()):
            if not order.is_active:
                continue

            mkt = self._market_prices.get(order.symbol)
            if mkt is None:
                continue

            should_trigger = False

            if order.type in (OrderType.STOP, OrderType.STOP_LIMIT) and order.stop_price is not None:
                if order.side == OrderSide.SELL and mkt <= order.stop_price:
                    should_trigger = True
                elif order.side == OrderSide.BUY and mkt >= order.stop_price:
                    should_trigger = True

            elif order.type == OrderType.TRAILING_STOP and order.stop_price is not None:
                if order.side == OrderSide.SELL and mkt <= order.stop_price:
                    should_trigger = True
                elif order.side == OrderSide.BUY and mkt >= order.stop_price:
                    should_trigger = True

            if should_trigger:
                self._simulate_fill(order)
                triggered.append(order)

                for other in list(self._orders.values()):
                    if (
                        other.id != order.id
                        and other.parent_order_id == order.id
                        and other.is_active
                    ):
                        self.cancel_order(other.id)

        return triggered

    # ------------------------------------------------------------------
    # Bulk operations
    # ------------------------------------------------------------------

    def expire_day_orders(self) -> list[Order]:
        """Expire all DAY time-in-force orders that are still open."""
        expired: list[Order] = []
        for order in list(self._orders.values()):
            if (
                order.is_active
                and order.time_in_force == TimeInForce.DAY
            ):
                order.status = OrderStatus.EXPIRED
                order.updated_at = self._now()
                self._record_order_snapshot(order)
                expired.append(order)
        return expired

    def get_portfolio_value(self) -> dict[str, Any]:
        """Calculate total portfolio value including cash equivalent."""
        positions = self.get_positions(include_zero=False)
        total_market = sum(p.market_value for p in positions)
        total_unrealized = sum(p.unrealized_pnl for p in positions)
        total_realized = sum(p.realized_pnl for p in positions)
        total_margin = sum(p.margin_used for p in positions)

        return {
            "total_market_value": round(total_market, 2),
            "total_unrealized_pnl": round(total_unrealized, 2),
            "total_realized_pnl": round(total_realized, 2),
            "total_pnl": round(total_unrealized + total_realized, 2),
            "margin_used": round(total_margin, 2),
            "available_margin": round(max(0, 1_000_000 - total_margin), 2),
            "position_count": len(positions),
        }

    def reset(self) -> None:
        """Reset the entire OMS state."""
        self._orders.clear()
        self._fills.clear()
        self._positions.clear()
        self._order_history.clear()
        self._daily_notional = 0.0
        self._last_reset_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
