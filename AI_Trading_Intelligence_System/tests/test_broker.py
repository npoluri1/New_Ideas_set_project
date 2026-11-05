"""
Broker Suite tests — the moomoo / IBKR / Kite-style multi-market surface.
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_broker.py
# Purpose: Exercise the broker suite module functions (universe, quotes, depth, margin,
# orders incl. bracket/OCO and Indian segments, options greeks, futures, screener,
# currency conversion, calendars, analytics, alerts) offline and deterministically.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import pytest

from src.broker import account, alerts, analytics, calendars, engine, futures, margin, options, orders, screener, universe


def _reset():
    engine.reset_state()


# ---------------------------------------------------------------------------
# Universe / quotes / depth
# ---------------------------------------------------------------------------
class TestUniverseQuotes:
    def test_universe_size(self):
        assert len(universe.all_instruments()) >= 40

    def test_cross_market_coverage(self):
        countries = {i["country"] for i in universe.all_instruments()}
        assert {"US", "IN", "SG", "HK"} <= countries

    def test_quote_shape(self):
        q = engine.quote("AAPL")
        for key in ("symbol", "last", "bid", "ask", "changePct", "currency"):
            assert key in q
        assert q["ask"] >= q["bid"]

    def test_depth_rows(self):
        d = engine.depth("RELIANCE", levels=10)
        assert len(d["levels"]) == 10
        assert d["levels"][0]["bid"] < d["levels"][0]["ask"]

    def test_depth_spread(self):
        d = engine.depth("NVDA")
        assert d["spread"] >= 0

    def test_markets_rollup(self):
        ms = universe.markets()
        by_country = {m["country"]: m for m in ms}
        assert by_country["US"]["symbols"] > 0
        assert "INR" in by_country["IN"]["currencies"]

    def test_shortability_flagged(self):
        inst = universe.instrument("AAPL")
        assert "shortable" in inst and "borrowFee" in inst


# ---------------------------------------------------------------------------
# Margin
# ---------------------------------------------------------------------------
class TestMargin:
    def test_summary_keys(self):
        _reset()
        s = margin.margin_summary()
        for key in ("cashUsd", "buyingPower", "available", "maintenanceMargin", "portfolioValue"):
            assert key in s
        assert s["cashUsd"] > 0

    def test_indian_segments(self):
        # Metadata: MIS (intraday ~20%) should need less margin than CNC (100% delivery).
        mis = margin.initial_margin("RELIANCE", 10, "buy", "market", 2950.0, segment="MIS")
        cnc = margin.initial_margin("RELIANCE", 10, "buy", "market", 2950.0, segment="CNC")
        assert mis < cnc

    def test_futures_margin(self):
        req = margin.initial_margin("NIFTY-FUT", 75, "buy", "market", 25000.0, segment="NRML")
        assert req > 0

    def test_calculator(self):
        _reset()
        c = margin.calculate("AAPL", 10, side="buy", price=200.0)
        assert c["symbol"] == "AAPL"
        assert c["leverage"] > 0


# ---------------------------------------------------------------------------
# Orders
# ---------------------------------------------------------------------------
class TestOrders:
    def test_buy_fills_sell_fills(self):
        _reset()
        b = orders.place_order("AAPL", 2, "buy", "market")
        assert b["orders"][0]["status"] == "FILLED"
        s = orders.place_order("AAPL", 1, "sell", "market")
        assert s["orders"][0]["status"] == "FILLED"

    def test_short_blocked_when_not_shortable(self):
        _reset()
        with pytest.raises(orders.OrderValidationError):
            orders.place_order("AAPL", 1, "sell", "market")  # no position, hash may block

    def test_unknown_symbol(self):
        _reset()
        with pytest.raises(orders.OrderValidationError):
            orders.place_order("ZZZ-UNKNOWN", 1, "buy", "market")

    def test_limit_order(self):
        _reset()
        o = orders.place_order("MSFT", 1, "buy", "limit", price=100.0)
        assert o["orders"][0]["fillPrice"] == 100.0

    def test_stop_order_tif(self):
        _reset()
        o = orders.place_order("TSLA", 1, "buy", "stop", stop_price=250.0, tif="GTC")
        assert o["orders"][0]["tif"] == "GTC"

    def test_bracket_creates_oco_legs(self):
        _reset()
        orders.place_order("NVDA", 3, "buy", "market")
        res = orders.place_order("NVDA", 1, "sell", "bracket", take_profit=160.0, stop_loss=120.0)
        titles = [x.get("relation") for x in res["orders"]]
        assert "take_profit" in titles
        assert "stop_loss" in titles
        tp = next(x for x in res["orders"] if x.get("relation") == "take_profit")
        sl = next(x for x in res["orders"] if x.get("relation") == "stop_loss")
        assert tp["oco"] == sl["id"] and sl["oco"] == tp["id"]

    def test_bracket_requires_leg(self):
        _reset()
        orders.place_order("NVDA", 3, "buy", "market")
        with pytest.raises(orders.OrderValidationError):
            orders.place_order("NVDA", 1, "sell", "bracket")

    def test_order_history_and_cancel(self):
        _reset()
        orders.place_order("NVDA", 1, "buy", "market")
        res = orders.place_order("NVDA", 1, "sell", "bracket", take_profit=160.0, stop_loss=120.0)
        open_leg = next(x for x in res["orders"] if x.get("relation") == "take_profit")
        assert orders.cancel_order(open_leg["id"])["status"] == "CANCELLED"

    def test_positions_marked(self):
        _reset()
        orders.place_order("AAPL", 4, "buy", "market")
        pos = engine.BROKER.positions["AAPL"]
        assert pos["qty"] == 4
        assert pos["last"] > 0


# ---------------------------------------------------------------------------
# Options + futures
# ---------------------------------------------------------------------------
class TestDerivatives:
    def test_options_chain_shape(self):
        c = options.chain("AAPL")
        assert c["symbol"] == "AAPL"
        assert len(c["contracts"]) == 9
        row = c["contracts"][0]
        for leg in ("call", "put"):
            for g in ("delta", "gamma", "theta", "vega", "iv", "bid", "ask"):
                assert g in row[leg]

    def test_greeks_call_positive(self):
        c = options.chain("AAPL")
        assert c["contracts"][4]["call"]["delta"] > 0

    def test_put_delta_negative(self):
        c = options.chain("AAPL")
        assert c["contracts"][4]["put"]["delta"] < 0

    def test_futures_board(self):
        fs = futures.contacts()
        assert len(fs) >= 12
        codes = {f["code"] for f in fs}
        assert any("NIFTY" in c for c in codes)

    def test_futures_price_for(self):
        fs = futures.contacts()
        assert futures.price_for(fs[0]["code"]) > 0


# ---------------------------------------------------------------------------
# Screener
# ---------------------------------------------------------------------------
class TestScreener:
    def test_prebuilt(self):
        screens = screener.list_prebuilt()
        ids = {s["id"] for s in screens}
        assert {"gainers", "most-active", "india-large"} <= ids

    def test_run_filters(self):
        _reset()
        r = screener.run({"country": "US", "type": "stock"})
        assert r["total"] > 0
        assert all(x["country"] == "US" for x in r["rows"])

    def test_rsi_oversold(self):
        r = screener.run({"rsiMax": 35})
        assert all(x["rsi"] <= 35 for x in r["rows"])

    def test_sort_by_change(self):
        r = screener.run({"sort": "changePct", "order": "desc", "limit": 5})
        vals = [x["changePct"] for x in r["rows"]]
        assert vals == sorted(vals, reverse=True)


# ---------------------------------------------------------------------------
# Account / currencies
# ---------------------------------------------------------------------------
class TestAccount:
    def test_profile_kyc(self):
        p = account.profile()
        assert p["kyc"]["status"] == "APPROVED"

    def test_funds_buckets(self):
        f = account.funds()
        assert f["totalUsd"] > 0
        assert any(b["currency"] == "USD" for b in f["balances"])

    def test_convert(self):
        _reset()
        before = account.funds()["totalUsd"]
        res = account.convert(1000, "USD", "SGD")
        assert res["from"] == "USD" and res["to"] == "SGD"
        assert abs(account.funds()["totalUsd"] - before) < 0.01  # value-preserving

    def test_convert_insufficient(self):
        _reset()
        with pytest.raises(ValueError):
            account.convert(10**12, "SGD", "USD")

    def test_rates(self):
        assert "USD" in account.rates()["rates"]


# ---------------------------------------------------------------------------
# Calendars
# ---------------------------------------------------------------------------
class TestCalendars:
    def test_dividends(self):
        d = calendars.dividends()
        assert len(d["calendar"]) > 0
        for row in d["calendar"]:
            assert row["exDate"] and row["payDate"]

    def test_dividends_past(self):
        d = calendars.dividends(status="paid")
        assert len(d["calendar"]) > 0

    def test_earnings(self):
        e = calendars.earnings()
        assert len(e["calendar"]) > 0

    def test_ipos(self):
        i = calendars.ipos()
        assert len(i["calendar"]) >= 3


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------
class TestAnalytics:
    def test_portfolio(self):
        _reset()
        p = analytics.portfolio()
        assert p["totalValue"] > 0
        assert p["holdings"]
        assert "rebalance" in p

    def test_rebalance_suggestions(self):
        _reset()
        p = analytics.portfolio()
        assert isinstance(p["rebalance"], list)


# ---------------------------------------------------------------------------
# Watchlists & alerts
# ---------------------------------------------------------------------------
class TestWatchAndAlerts:
    def test_watchlists_seeded(self):
        w = alerts.watchlists()
        assert set(w.keys()) >= {"US", "INDIA"}

    def test_watchlist_create_add_remove(self):
        _reset()
        alerts.create_watchlist("TEST")
        alerts.add_to_watchlist("TEST", "AAPL")
        assert "AAPL" in alerts.watchlists()["TEST"]["symbols"]
        alerts.remove_from_watchlist("TEST", "AAPL")
        assert "AAPL" not in alerts.watchlists()["TEST"]["symbols"]

    def test_watchlist_duplicate_error(self):
        _reset()
        with pytest.raises(ValueError):
            alerts.create_watchlist("US")

    def test_alert_create_and_list(self):
        _reset()
        alerts.create_alert("AAPL", "above", 500.0)
        assert len(alerts.list_alerts()) == 1

    def test_alert_bad_condition(self):
        _reset()
        with pytest.raises(ValueError):
            alerts.create_alert("AAPL", "beside", 10.0)

    def test_alert_check_and_arm(self):
        _reset()
        a = alerts.create_alert("AAPL", "below", 99999.0)  # instantly triggered
        res = alerts.check_alerts()
        assert len(res["triggered"]) == 1
        armed = alerts.arm_alert(a["id"])
        assert armed["status"] == "ARMED"

    def test_alert_delete(self):
        _reset()
        a = alerts.create_alert("AAPL", "above", 999.0)
        assert alerts.delete_alert(a["id"])["deleted"] == a["id"]
        assert alerts.list_alerts() == []