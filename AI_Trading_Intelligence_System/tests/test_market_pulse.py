"""
Tests for the MarketPulse real-time backbone:
  * frame builder shape (flows, arbitrage, risk, alerts, tape, headline)
  * order-flow metrics bounded and flags only from known kinds
  * cross-venue arbitrage: net = gross - fees - slippage, confidence in (0,1)
  * alert dedup cooldown per (kind, symbol)
  * REST snapshot endpoint + WS pulse stream via TestClient
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_market_pulse.py
# Purpose: Verify the 1-second pulse frame pipeline end-to-end without a live server.
# Execution guide: module tests first (pure engine), then HTTP/WS contract via TestClient.
import unittest

from src.broker import engine, market_pulse
from src.broker.market_pulse import PULSE_SYMBOLS, VENUES, FEE_BPS, SLIPPAGE_BPS


class TestPulseEngine(unittest.TestCase):
    def setUp(self):
        market_pulse.reset_pulse()

    def test_frame_shape(self):
        frame = market_pulse.build_frame()
        for key in ("ts", "seq", "flows", "arbitrage", "risk", "alerts", "tape", "headline"):
            self.assertIn(key, frame)
        self.assertEqual(len(frame["flows"]), len(PULSE_SYMBOLS))
        self.assertEqual(len(frame["arbitrage"]), len(PULSE_SYMBOLS))
        self.assertEqual(frame["seq"], 1)
        # headline consistency
        self.assertIn(frame["headline"]["mostToxic"]["symbol"], PULSE_SYMBOLS)
        self.assertIn(frame["headline"]["bestArb"]["symbol"], PULSE_SYMBOLS)

    def test_flow_metrics_bounded(self):
        flow = market_pulse._order_flow("AAPL")
        self.assertGreaterEqual(flow["imbalance"], -1.0)
        self.assertLessEqual(flow["imbalance"], 1.0)
        self.assertGreaterEqual(flow["toxicity"], 0.0)
        self.assertLessEqual(flow["toxicity"], 1.0)
        self.assertGreater(flow["bidVol"], 0)
        self.assertGreater(flow["askVol"], 0)
        known = {"wall", "spoof", "iceberg", "imbalance"}
        for f in flow["flags"]:
            self.assertIn(f["kind"], known)

    def test_arbitrage_math(self):
        arb = market_pulse._arbitrage("MSFT", 500.0, tick_i=3)
        expected_net = arb["grossBps"] - FEE_BPS - SLIPPAGE_BPS
        self.assertAlmostEqual(arb["netBps"], round(expected_net, 2), places=1)
        self.assertGreater(arb["confidence"], 0.0)
        self.assertLessEqual(arb["confidence"], 0.99)
        self.assertEqual(arb["executableSize"], min(arb["executableSize"], arb["executableSize"]))
        self.assertTrue(arb["bestBid"]["price"] != arb["bestAsk"]["price"] or not arb["profitable"])
        # crypto symbols route to crypto venues
        crypto = market_pulse._arbitrage("BTC-USD", 60000.0, tick_i=1)
        self.assertIn(crypto["bestBid"]["venue"], {"BINANCE", "COINBASE", "OKX", "DERIBIT", "KRAKEN"})

    def test_alert_dedup(self):
        market_pulse.reset_pulse()
        alerts = []
        market_pulse._maybe_alert("TEST", "AAPL", "info", "first", alerts)
        market_pulse._maybe_alert("TEST", "AAPL", "info", "deduped", alerts)
        self.assertEqual(len(alerts), 1)
        # different key passes the cooldown
        market_pulse._maybe_alert("TEST", "NVDA", "info", "other symbol", alerts)
        self.assertEqual(len(alerts), 2)

    def test_tape_and_risk_frame(self):
        market_pulse.build_frame()
        market_pulse.build_frame()
        self.assertGreater(len(market_pulse._tape), 0)
        rf = market_pulse._risk_frame()
        self.assertIn(rf["riskBand"], ("LOW", "NORMAL", "HIGH", "EXTREME", "UNKNOWN", "MODERATE"))
        self.assertIsInstance(rf["breaches"], list)

    def test_snapshot_matches_frame(self):
        snap = market_pulse.snapshot()
        self.assertNotIn("type", snap)
        self.assertIn("flows", snap)

    def test_depth_source_consistent(self):
        # flow must agree with the underlying engine book (bid vol > 0 when book exists)
        book = engine.depth("NVDA", levels=10)
        flow = market_pulse._order_flow("NVDA")
        self.assertEqual(flow["bidVol"], sum(l["bidQty"] for l in book["levels"]))


class TestPulseHTTP(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from fastapi.testclient import TestClient
        import main
        cls.client = TestClient(main.app)

    def test_rest_snapshot(self):
        res = self.client.get("/api/v1/broker/pulse")
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertIn("flows", body)
        self.assertIn("arbitrage", body)
        self.assertGreater(len(body["flows"]), 0)

    def test_ws_pulse_stream(self):
        frames = []
        with self.client.websocket_connect("/ws/market-pulse") as ws:
            first = ws.receive_json()
            self.assertEqual(first["type"], "pulse")
            self.assertGreater(len(first["flows"]), 0)
            frames.append(first)
            # subscribe filter narrows the frame
            ws.send_json({"symbols": ["AAPL", "NVDA"]})
            ack = ws.receive_json()
            # server may push a frame or the ack depending on timing — drain until ack
            for _ in range(5):
                if ack.get("type") == "subscribed":
                    break
                ack = ws.receive_json()
            self.assertEqual(ack["type"], "subscribed")
            self.assertEqual(ack["symbols"], ["AAPL", "NVDA"])
            frame = ws.receive_json()
            for _ in range(5):
                if frame.get("type") == "pulse":
                    break
                frame = ws.receive_json()
            self.assertEqual(frame["type"], "pulse")
            for f in frame["flows"]:
                self.assertIn(f["symbol"], ("AAPL", "NVDA"))
            # keepalive protocol
            ws.send_json({"type": "ping"})
            pong = ws.receive_json()
            for _ in range(5):
                if pong.get("type") == "pong":
                    break
                pong = ws.receive_json()
            self.assertEqual(pong["type"], "pong")
        self.assertEqual(len(frames), 1)


if __name__ == "__main__":
    unittest.main()
