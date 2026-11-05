"""
Tests for the autonomous AI agent trading desk:
  * desk snapshot shape + agent roster
  * manual cycle run executes real paper trades
  * toggling an agent pauses/resumes it
  * global risk multiplier clamps and applies
  * flatten closes an agent's positions through the order pipeline
  * REST surface: /broker/agents endpoints via TestClient
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_agent_desk.py
# Purpose: Verify the multi-agent autonomous trading desk end to end at the module and
# HTTP layers, using the same TestClient pattern as tests/test_broker_ai.py.
# Execution guide: fixtures import the app first, module-level tests exercise the desk
# engine directly, and the TestClient class covers the REST surface.
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.broker import agent_desk, engine, orders, universe  # noqa: E402


class TestAgentDeskModule(unittest.TestCase):
    def setUp(self):
        engine.reset_state()
        self.desk = agent_desk

    def test_roster_has_six_desks(self):
        ids = {a["id"] for a in self.desk.AGENTS}
        self.assertEqual(ids, {"momentum", "contrarian", "scalper", "macro", "risk", "news"})

    def test_snapshot_shape(self):
        snap = self.desk.list_agents()
        self.assertIn("agents", snap)
        self.assertTrue(snap["paper"])
        self.assertEqual(len(snap["agents"]), 6)
        for a in snap["agents"]:
            for key in ("id", "name", "strategy", "enabled", "positions", "totalPnl", "trades", "log"):
                self.assertIn(key, a)

    def test_run_cycle_executes_real_trades(self):
        # Force several cycles with momentum visible so entries are highly likely.
        res = self.desk.run_cycle()
        self.assertIn("executed", res)
        self.assertIn("candidates", res)
        self.assertIn("ms", res)
        for _ in range(4):
            self.desk.run_cycle()
        snap = self.desk.list_agents()
        momentum = next(a for a in snap["agents"] if a["id"] == "momentum")
        self.assertGreaterEqual(momentum["decisions"] + momentum["trades"], 1,
                                "momentum desk should have decided or traded within 5 cycles")
        # Any fills recorded must reference real orders in the pipeline.
        desk_orders = [o for o in engine.BROKER.orders
                       if str(o.get("notes", "")).startswith("[agent:")]
        self.assertEqual(len(desk_orders), snap["totalTrades"])

    def test_toggle_pauses_agent(self):
        self.desk.set_agent_enabled("scalper", False)
        snap = self.desk.list_agents()
        scalper = next(a for a in snap["agents"] if a["id"] == "scalper")
        self.assertFalse(scalper["enabled"])
        self.desk.set_agent_enabled("scalper", True)
        snap = self.desk.list_agents()
        scalper = next(a for a in snap["agents"] if a["id"] == "scalper")
        self.assertTrue(scalper["enabled"])

    def test_toggle_unknown_agent_raises(self):
        with self.assertRaises(KeyError):
            self.desk.set_agent_enabled("nope", False)

    def test_global_risk_clamps(self):
        self.assertEqual(self.desk.set_global_risk(99.0)["globalRisk"], 2.0)
        self.assertEqual(self.desk.set_global_risk(0.01)["globalRisk"], 0.1)
        self.assertEqual(self.desk.set_global_risk(1.4)["globalRisk"], 1.4)

    def test_flatten_closes_positions(self):
        # Seed a momentum position via a real order, then mirror it into the desk state.
        sym = "AAPL"
        self.assertTrue(universe.has(sym))
        res = orders.place_order(symbol=sym, qty=3, side="buy", order_type="market", segment="CNC",
                                 notes="[agent:momentum] test seed")
        self.assertIn("orderId", res)
        st = self.desk._agent_state("momentum")
        st["positions"][sym] = {
            "side": "long", "qty": 3,
            "avgPrice": float(engine.quote(sym, advance=False)["last"]),
            "openedTs": 0, "entryReason": "test seed",
        }
        out = self.desk.flatten_agent("momentum")
        self.assertEqual(out["closed"], 1)
        self.assertEqual(len(st["positions"]), 0)
        fills = [t for t in self.desk._desk()["trade_log"] if t["agent"] == "momentum" and t["action"] == "close"]
        self.assertTrue(fills, "flatten must record a close fill")

    def test_reset_clears_state(self):
        self.desk.run_cycle()
        out = self.desk.reset_desk()
        self.assertTrue(out["reset"])
        desk = self.desk._desk()
        self.assertEqual(desk["cycle"], 0)
        self.assertEqual(desk["trade_log"], [])
        self.assertEqual(desk["agents"], {})


class TestAgentDeskHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        import main
        cls.client = TestClient(main.app)
        cls.base = "/api/v1/broker"

    @classmethod
    def setUp(cls):
        from src.broker import engine as _engine
        _engine.reset_state()

    def test_get_desk(self):
        r = self.client.get(f"{self.base}/agents")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertIn("agents", body)
        self.assertEqual(len(body["agents"]), 6)

    def test_run_cycle_http(self):
        r = self.client.post(f"{self.base}/agents/run-cycle")
        self.assertEqual(r.status_code, 200)
        body = r.json()
        self.assertTrue(body["ok"])
        self.assertIn("executed", body)

    def test_toggle_http(self):
        r = self.client.post(f"{self.base}/agents/news/toggle", json={"enabled": True})
        self.assertEqual(r.status_code, 200)
        self.assertTrue(r.json()["enabled"])
        r = self.client.post(f"{self.base}/agents/news/toggle", json={"enabled": False})
        self.assertEqual(r.status_code, 200)
        self.assertFalse(r.json()["enabled"])

    def test_toggle_unknown_404(self):
        r = self.client.post(f"{self.base}/agents/ghost/toggle", json={"enabled": True})
        self.assertEqual(r.status_code, 404)

    def test_risk_http(self):
        r = self.client.post(f"{self.base}/agents/risk", json={"risk": 1.25})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["globalRisk"], 1.25)

    def test_flatten_http(self):
        r = self.client.post(f"{self.base}/agents/risk/flatten")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["agent"], "risk")
        # Risk desk never opens positions, so closed == 0 is correct.
        self.assertEqual(r.json()["closed"], 0)


if __name__ == "__main__":
    unittest.main()
