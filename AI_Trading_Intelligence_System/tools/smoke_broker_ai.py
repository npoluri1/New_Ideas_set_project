"""Smoke: drive the new Broker AI surface end-to-end in-process (full app, real request path).

Checks the mounted routers in the real main.py app: /broker/ai/*, /broker/news*,
/broker/strategies*, /broker/risk/*, /broker/performance/*, /broker/ai/health.
Run: python tools/smoke_broker_ai.py
"""
# AUTO-DOCUMENTATION: logical comments: tools/smoke_broker_ai.py
# Purpose: Verify the new Broker AI & Analytics surface is mounted and answering correctly.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import json
import sys

sys.path.insert(0, ".")

from fastapi.testclient import TestClient  # noqa: E402


def main() -> int:
    import main as appmod

    client = TestClient(appmod.app)

    print("== Broker AI surface smoke ==")
    checks = []

    # 1) AI health probe
    r = client.get("/api/v1/broker/ai/health")
    checks.append(("ai health 200", r.status_code == 200 and r.json().get("ok") is True))
    print(f"  /broker/ai/health -> {r.status_code} {r.json()}")

    # 2) AI chat with tool-calling (portfolio intent)
    r = client.post("/api/v1/broker/ai/chat", json={"message": "Show me my portfolio"})
    body = r.json()
    checks.append(("ai chat reply", r.status_code == 200 and bool(body.get("reply"))))
    print(f"  /broker/ai/chat   -> {r.status_code} tool={body.get('toolUsed')} reply={body.get('reply', '')[:90]!r}")

    # 3) Quick prompts
    r = client.get("/api/v1/broker/ai/chat/quick-prompts")
    body = r.json()
    checks.append(("quick prompts", r.status_code == 200 and len(body.get("prompts", [])) >= 8))
    print(f"  quick-prompts     -> {r.status_code} count={len(body.get('prompts', []))}")

    # 4) News + sentiment
    r = client.get("/api/v1/broker/news?count=4")
    body = r.json()
    items = body.get("items", [])
    checks.append(("news items", r.status_code == 200 and len(items) >= 1 and -1 <= items[0]["sentiment"] <= 1))
    print(f"  /broker/news      -> {r.status_code} items={len(items)} first={items[0]['headline'][:60]!r}")

    r = client.get("/api/v1/broker/news/sentiment")
    checks.append(("sentiment rollup", r.status_code == 200))
    print(f"  /news/sentiment   -> {r.status_code} keys={sorted(list(r.json().keys()))[:6]}")

    # 5) Strategy lab
    r = client.get("/api/v1/broker/strategies")
    n_strats = r.json().get("count", 0)
    checks.append(("strategy catalog", r.status_code == 200 and n_strats >= 5))
    print(f"  /broker/strategies -> {r.status_code} count={n_strats}")

    r = client.post("/api/v1/broker/strategies/analyze", json={"strategy": "bull_call_spread", "symbol": "NVDA"})
    body = r.json()
    checks.append(("strategy analyze", r.status_code == 200 and body.get("status") == "SIMULATED" and body.get("legs")))
    print(f"  strategies/analyze -> {r.status_code} name={body.get('name')} maxLoss={body.get('maxLoss')} breakevens={body.get('breakevenPoints')}")

    # 6) Risk lab
    r = client.get("/api/v1/broker/risk/report")
    body = r.json()
    checks.append(("risk report", r.status_code == 200 and 0 <= body.get("riskScore", -1) <= 100))
    print(f"  /broker/risk/report -> {r.status_code} score={body.get('riskScore')} band={body.get('riskBand')} var%={body.get('var', {}).get('varPct')}")

    # 7) Performance
    r = client.get("/api/v1/broker/performance/equity-curve?days=60")
    body = r.json()
    checks.append(("equity curve", r.status_code == 200 and len(body.get("days", [])) == 60))
    print(f"  equity-curve      -> {r.status_code} days={len(body.get('days', []))} end={body.get('endValue')} ret={body.get('totalReturnPct')}%")

    r = client.get("/api/v1/broker/performance/monthly-returns")
    checks.append(("monthly returns", r.status_code == 200))
    print(f"  monthly-returns   -> {r.status_code}")

    # 8) WS quote streamer stats route (manager is mounted at host-root /ws, like /ws/prices)
    r = client.get("/ws/stats")
    checks.append(("ws stats", r.status_code == 200 and r.json().get("running") is not None))
    print(f"  /ws/stats         -> {r.status_code} {r.json()}")

    ok = all(passed for _, passed in checks)
    failed = [name for name, passed in checks if not passed]
    print(f"\nRESULT: {'ALL OK' if ok else 'FAILED: ' + ', '.join(failed)} ({sum(1 for _, p in checks if p)}/{len(checks)})")
    return 0 if ok else 1


if __name__ == "__main__":
    raise SystemExit(main())
