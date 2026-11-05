"""
Watchlist & Alerts — Price alerts, technical alerts, portfolio alerts, news alerts.
"""
# AUTO-DOCUMENTATION: logical comments: src/trading/watchlist_alerts.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import uuid
import json
from enum import Enum
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field


# Purpose: Define the class `AlertType` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AlertType(Enum):
    PRICE_ABOVE = "price_above"
    PRICE_BELOW = "price_below"
    PRICE_CROSS = "price_cross"
    PCT_CHANGE = "pct_change"
    VOLUME_SPIKE = "volume_spike"
    RSI_OVERSOLD = "rsi_oversold"
    RSI_OVERBOUGHT = "rsi_overbought"
    MACD_CROSS = "macd_cross"
    BOLLINGER_SQUEEZE = "bollinger_squeeze"
    NEW_HIGH = "new_high"
    NEW_LOW = "new_low"
    EARNINGS_DATE = "earnings_date"
    CUSTOM = "custom"


# Purpose: Define the class `Alert` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class Alert:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    symbol: str = ""
    alert_type: AlertType = AlertType.PRICE_ABOVE
    condition_value: float = 0.0
    current_value: float = 0.0
    message: str = ""
    triggered: bool = False
    triggered_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.now)
    repeat: bool = False
    active: bool = True
    comparison_data: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "symbol": self.symbol,
            "alert_type": self.alert_type.value,
            "condition_value": self.condition_value,
            "current_value": self.current_value,
            "message": self.message,
            "triggered": self.triggered,
            "triggered_at": self.triggered_at.isoformat() if self.triggered_at else None,
            "created_at": self.created_at.isoformat(),
            "repeat": self.repeat,
            "active": self.active,
            "comparison_data": self.comparison_data,
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Alert":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            symbol=data.get("symbol", ""),
            alert_type=AlertType(data.get("alert_type", "price_above")),
            condition_value=data.get("condition_value", 0.0),
            current_value=data.get("current_value", 0.0),
            message=data.get("message", ""),
            triggered=data.get("triggered", False),
            triggered_at=(
                datetime.fromisoformat(data["triggered_at"])
                if data.get("triggered_at")
                else None
            ),
            created_at=(
                datetime.fromisoformat(data["created_at"])
                if data.get("created_at")
                else datetime.now()
            ),
            repeat=data.get("repeat", False),
            active=data.get("active", True),
            comparison_data=data.get("comparison_data", {}),
        )


# Purpose: Define the class `Watchlist` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class Watchlist:
    id: str = field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = ""
    symbols: List[str] = field(default_factory=list)
    created_at: datetime = field(default_factory=datetime.now)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "id": self.id,
            "name": self.name,
            "symbols": self.symbols,
            "created_at": self.created_at.isoformat(),
        }

    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> "Watchlist":
        return cls(
            id=data.get("id", str(uuid.uuid4())[:8]),
            name=data.get("name", ""),
            symbols=data.get("symbols", []),
            created_at=(
                datetime.fromisoformat(data["created_at"])
                if data.get("created_at")
                else datetime.now()
            ),
        )


# Purpose: Define the class `AlertManager` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AlertManager:
    def __init__(self):
        self.alerts: Dict[str, Alert] = {}
        self.watchlists: Dict[str, Watchlist] = {}
        self._history: List[Dict[str, Any]] = []

    def create_alert(
        self,
        symbol: str,
        alert_type: AlertType,
        condition_value: float,
        message: str = "",
        repeat: bool = False,
    ) -> Alert:
        if not message:
            message = f"{symbol} {alert_type.value} at {condition_value}"
        alert = Alert(
            symbol=symbol.upper(),
            alert_type=alert_type,
            condition_value=condition_value,
            message=message,
            repeat=repeat,
        )
        self.alerts[alert.id] = alert
        return alert

    def check_alerts(self, market_data: Dict[str, Any]) -> List[Alert]:
        triggered = []
        now = datetime.now()
        for alert in list(self.alerts.values()):
            if not alert.active:
                continue
            if alert.triggered and not alert.repeat:
                continue
            symbol = alert.symbol
            if symbol not in market_data:
                continue
            data = market_data[symbol]
            current_price = data.get("price", 0.0)
            current_volume = data.get("volume", 0)
            current_rsi = data.get("rsi", 50.0)
            prev_price = data.get("prev_price", current_price)
            prev_macd = alert.comparison_data.get("prev_macd", data.get("macd", 0.0))
            current_macd = data.get("macd", 0.0)
            current_signal = data.get("macd_signal", 0.0)
            bb_upper = data.get("bb_upper", current_price * 1.02)
            bb_lower = data.get("bb_lower", current_price * 0.98)
            bb_mid = (bb_upper + bb_lower) / 2
            bb_width = (bb_upper - bb_lower) / bb_mid if bb_mid else 0
            period_high = data.get("period_high", current_price)
            period_low = data.get("period_low", current_price)
            avg_volume = data.get("avg_volume", current_volume)

            if alert.triggered and alert.repeat:
                was_triggered = True
                alert.triggered = False
                alert.triggered_at = None
            else:
                was_triggered = False

            condition_met = False
            if alert.alert_type == AlertType.PRICE_ABOVE:
                condition_met = current_price >= alert.condition_value
            elif alert.alert_type == AlertType.PRICE_BELOW:
                condition_met = current_price <= alert.condition_value
            elif alert.alert_type == AlertType.PRICE_CROSS:
                cross_level = alert.condition_value
                condition_met = (
                    prev_price < cross_level <= current_price
                    or prev_price > cross_level >= current_price
                )
            elif alert.alert_type == AlertType.PCT_CHANGE:
                if prev_price > 0:
                    pct_change = abs((current_price - prev_price) / prev_price) * 100
                    condition_met = pct_change >= alert.condition_value
                else:
                    condition_met = False
            elif alert.alert_type == AlertType.VOLUME_SPIKE:
                if avg_volume > 0:
                    vol_ratio = current_volume / avg_volume
                    condition_met = vol_ratio >= alert.condition_value
                else:
                    condition_met = False
            elif alert.alert_type == AlertType.RSI_OVERSOLD:
                condition_met = current_rsi <= alert.condition_value
            elif alert.alert_type == AlertType.RSI_OVERBOUGHT:
                condition_met = current_rsi >= alert.condition_value
            elif alert.alert_type == AlertType.MACD_CROSS:
                prev_macd_val = alert.comparison_data.get("prev_macd", 0.0)
                prev_signal = alert.comparison_data.get("prev_signal", 0.0)
                bullish_cross = prev_macd_val < prev_signal and current_macd > current_signal
                bearish_cross = prev_macd_val > prev_signal and current_macd < current_signal
                if alert.condition_value > 0:
                    condition_met = bullish_cross
                elif alert.condition_value < 0:
                    condition_met = bearish_cross
                else:
                    condition_met = bullish_cross or bearish_cross
            elif alert.alert_type == AlertType.BOLLINGER_SQUEEZE:
                avg_width = data.get("avg_bb_width", 0.05)
                condition_met = bb_width < alert.condition_value and bb_width < avg_width * 0.7
            elif alert.alert_type == AlertType.NEW_HIGH:
                condition_met = current_price >= period_high and period_high > 0
            elif alert.alert_type == AlertType.NEW_LOW:
                condition_met = current_price <= period_low and period_low > 0
            elif alert.alert_type == AlertType.EARNINGS_DATE:
                earnings_date = data.get("earnings_date")
                if earnings_date:
                    if isinstance(earnings_date, str):
                        earnings_date = datetime.fromisoformat(earnings_date)
                    days_until = (earnings_date - now).days
                    condition_met = 0 <= days_until <= alert.condition_value
            elif alert.alert_type == AlertType.CUSTOM:
                custom_check = data.get("custom_check")
                if callable(custom_check):
                    condition_met = custom_check(alert)
                else:
                    condition_met = data.get("custom_value", 0) == alert.condition_value

            alert.comparison_data["prev_macd"] = current_macd
            alert.comparison_data["prev_signal"] = current_signal
            alert.current_value = current_price

            if condition_met and not was_triggered:
                alert.triggered = True
                alert.triggered_at = now
                triggered.append(alert)
                self._history.append(
                    {
                        "alert_id": alert.id,
                        "symbol": alert.symbol,
                        "alert_type": alert.alert_type.value,
                        "triggered_at": now.isoformat(),
                        "current_value": current_price,
                        "condition_value": alert.condition_value,
                        "message": alert.message,
                    }
                )
                if not alert.repeat:
                    alert.active = False

        return triggered

    def get_alerts(self, symbol: Optional[str] = None) -> List[Alert]:
        alerts = list(self.alerts.values())
        if symbol:
            alerts = [a for a in alerts if a.symbol == symbol.upper()]
        return sorted(alerts, key=lambda a: a.created_at, reverse=True)

    def get_active_alerts(self) -> List[Alert]:
        return [
            a for a in self.alerts.values() if a.active and not a.triggered
        ]

    def get_triggered_alerts(self) -> List[Alert]:
        return [a for a in self.alerts.values() if a.triggered]

    def delete_alert(self, alert_id: str) -> bool:
        if alert_id in self.alerts:
            del self.alerts[alert_id]
            return True
        return False

    def pause_alert(self, alert_id: str) -> bool:
        alert = self.alerts.get(alert_id)
        if alert:
            alert.active = False
            return True
        return False

    def resume_alert(self, alert_id: str) -> bool:
        alert = self.alerts.get(alert_id)
        if alert:
            alert.active = True
            return True
        return False

    def create_watchlist(self, name: str, symbols: List[str]) -> Watchlist:
        watchlist = Watchlist(name=name, symbols=[s.upper() for s in symbols])
        self.watchlists[watchlist.id] = watchlist
        return watchlist

    def add_to_watchlist(self, watchlist_id: str, symbol: str) -> bool:
        watchlist = self.watchlists.get(watchlist_id)
        if watchlist:
            sym = symbol.upper()
            if sym not in watchlist.symbols:
                watchlist.symbols.append(sym)
            return True
        return False

    def remove_from_watchlist(self, watchlist_id: str, symbol: str) -> bool:
        watchlist = self.watchlists.get(watchlist_id)
        if watchlist:
            sym = symbol.upper()
            if sym in watchlist.symbols:
                watchlist.symbols.remove(sym)
                return True
            return False
        return False

    def get_watchlists(self) -> List[Watchlist]:
        return list(self.watchlists.values())

    def get_watchlist(self, watchlist_id: str) -> Optional[Watchlist]:
        return self.watchlists.get(watchlist_id)

    def get_watchlist_performance(
        self, watchlist_id: str, period: str = "1d", market_data: Optional[Dict] = None
    ) -> Dict[str, Any]:
        watchlist = self.watchlists.get(watchlist_id)
        if not watchlist:
            return {"error": "Watchlist not found"}
        if market_data is None:
            market_data = {}

        period_multiplier = {
            "1d": 1, "1w": 5, "1m": 22, "3m": 66, "1y": 252, "5d": 5
        }
        days = period_multiplier.get(period, 1)

        results = {}
        total_change = 0.0
        count = 0
        for symbol in watchlist.symbols:
            data = market_data.get(symbol, {})
            current_price = data.get("price", 0.0)
            historical_price = data.get(f"price_{period}", current_price * 0.98)
            if historical_price > 0:
                change_pct = ((current_price - historical_price) / historical_price) * 100
            else:
                change_pct = 0.0
            results[symbol] = {
                "current_price": current_price,
                "change_pct": round(change_pct, 2),
                "volume": data.get("volume", 0),
                "rsi": data.get("rsi", 50.0),
                "trend": "up" if change_pct > 0 else "down" if change_pct < 0 else "flat",
            }
            total_change += change_pct
            count += 1

        avg_change = total_change / count if count > 0 else 0.0
        best = max(results.items(), key=lambda x: x[1]["change_pct"])[0] if results else None
        worst = min(results.items(), key=lambda x: x[1]["change_pct"])[0] if results else None

        return {
            "watchlist_id": watchlist_id,
            "name": watchlist.name,
            "period": period,
            "symbols": results,
            "avg_change_pct": round(avg_change, 2),
            "best_performer": best,
            "worst_performer": worst,
            "symbol_count": count,
        }

    def create_screen_alert(
        self,
        filters: Dict[str, Any],
        alert_type: AlertType,
        message: str = "",
    ) -> List[Alert]:
        symbols = filters.get("symbols", [])
        if not symbols:
            return []

        created = []
        for symbol in symbols:
            condition_value = filters.get("condition_value", 0.0)
            if not message:
                msg = f"Screen alert: {symbol} matched filters"
            else:
                msg = f"{message} - {symbol}"
            alert = self.create_alert(
                symbol=symbol,
                alert_type=alert_type,
                condition_value=condition_value,
                message=msg,
                repeat=filters.get("repeat", False),
            )
            alert.comparison_data["screen_filters"] = filters
            created.append(alert)
        return created

    def bulk_create_price_alerts(
        self, symbol: str, levels: List[float], alert_type: AlertType = AlertType.PRICE_ABOVE
    ) -> List[Alert]:
        alerts = []
        for level in levels:
            if alert_type == AlertType.PRICE_ABOVE:
                msg = f"{symbol.upper()} price above ${level:.2f}"
            elif alert_type == AlertType.PRICE_BELOW:
                msg = f"{symbol.upper()} price below ${level:.2f}"
            else:
                msg = f"{symbol.upper()} price alert at ${level:.2f}"
            alert = self.create_alert(
                symbol=symbol,
                alert_type=alert_type,
                condition_value=level,
                message=msg,
            )
            alerts.append(alert)
        return alerts

    def export_alerts(self) -> str:
        data = {
            "alerts": [a.to_dict() for a in self.alerts.values()],
            "watchlists": [w.to_dict() for w in self.watchlists.values()],
            "history": self._history,
            "exported_at": datetime.now().isoformat(),
        }
        return json.dumps(data, indent=2)

    def import_alerts(self, data: str) -> Dict[str, int]:
        parsed = json.loads(data)
        alert_count = 0
        watchlist_count = 0
        for alert_data in parsed.get("alerts", []):
            alert = Alert.from_dict(alert_data)
            self.alerts[alert.id] = alert
            alert_count += 1
        for wl_data in parsed.get("watchlists", []):
            watchlist = Watchlist.from_dict(wl_data)
            self.watchlists[watchlist.id] = watchlist
            watchlist_count += 1
        if "history" in parsed:
            self._history.extend(parsed["history"])
        return {"alerts_imported": alert_count, "watchlists_imported": watchlist_count}

    def get_statistics(self) -> Dict[str, Any]:
        now = datetime.now()
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        all_alerts = list(self.alerts.values())
        triggered_today = [
            a
            for a in all_alerts
            if a.triggered and a.triggered_at and a.triggered_at >= today_start
        ]
        by_type: Dict[str, int] = {}
        for a in all_alerts:
            by_type[a.alert_type.value] = by_type.get(a.alert_type.value, 0) + 1
        triggered_by_type: Dict[str, int] = {}
        for a in triggered_today:
            triggered_by_type[a.alert_type.value] = triggered_by_type.get(
                a.alert_type.value, 0
            ) + 1
        by_symbol: Dict[str, int] = {}
        for a in all_alerts:
            by_symbol[a.symbol] = by_symbol.get(a.symbol, 0) + 1
        top_symbols = sorted(by_symbol.items(), key=lambda x: x[1], reverse=True)[:5]
        return {
            "total_alerts": len(all_alerts),
            "active_alerts": len(self.get_active_alerts()),
            "triggered_alerts": len(self.get_triggered_alerts()),
            "triggered_today": len(triggered_today),
            "paused_alerts": len([a for a in all_alerts if not a.active and not a.triggered]),
            "repeat_alerts": len([a for a in all_alerts if a.repeat]),
            "total_watchlists": len(self.watchlists),
            "total_symbols_tracked": sum(
                len(w.symbols) for w in self.watchlists.values()
            ),
            "alerts_by_type": by_type,
            "triggered_by_type": triggered_by_type,
            "alerts_by_symbol": by_symbol,
            "top_symbols": dict(top_symbols),
            "history_events": len(self._history),
            "last_24h_triggered": len(
                [
                    a
                    for a in all_alerts
                    if a.triggered
                    and a.triggered_at
                    and a.triggered_at >= now - timedelta(hours=24)
                ]
            ),
        }
