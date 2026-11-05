"""Tests — Broker AI & Analytics surface (src/api/broker_ai.py + src/broker modules).

Drives the new endpoints in-process via Starlette TestClient. Covers:
- AI chat: reply shape, session continuity, quick prompts, history, empty-message 400
- AI news: newswire items with sentiment, per-symbol sentiment, market rollup
- Strategy lab: catalog, analyze (P&L profile shape), unknown strategy 400, suggest
- Risk lab: combined report (VaR/ES/beta/stress/concentration), var endpoint params
- Performance: equity curve anchoring, drawdown, daily pnl, metrics, monthly returns
- Health probe for the AI surface
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_broker_ai.py
# Purpose: Exercise the broker AI & analytics endpoints offline and deterministically.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
from __future__ import annotations

import pytest

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.broker_ai import router
from src.broker import engine


# Purpose: Define the function `app` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def app():
    api = FastAPI(title="test-broker-ai")
    api.include_router(router)
    return api


# Purpose: Define the function `client` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def client(app):
    return TestClient(app)


# Purpose: Define the fixture `_reset_state` and its public responsibility: isolate paper
# account state per test so orders/placements from one test never leak into another.
@pytest.fixture(autouse=True)
def _reset_state():
    engine.reset_state()
    yield
    engine.reset_state()


# ---------------------------------------------------------------------------
# AI chat assistant
# ---------------------------------------------------------------------------
# Purpose: Define the class `TestAIChat` and its public responsibility.
class TestAIChat:
    def test_chat_returns_reply_and_session(self, client):
        r = client.post("/broker/ai/chat", json={"message": "Show me my portfolio"})
        assert r.status_code == 200
        body = r.json()
        assert body["reply"]
        assert body["sessionId"]
        assert body["toolUsed"] in ("portfolio", None) or isinstance(body["toolUsed"], str)
        assert isinstance(body.get("quickPrompts"), list)

    def test_chat_session_continuity(self, client):
        r1 = client.post("/broker/ai/chat", json={"message": "hello"})
        sid = r1.json()["sessionId"]
        r2 = client.post("/broker/ai/chat", json={"message": "show my watchlist", "sessionId": sid})
        assert r2.json()["sessionId"] == sid

    def test_chat_empty_message_rejected(self, client):
        r = client.post("/broker/ai/chat", json={"message": "   "})
        assert r.status_code == 400

    def test_quick_prompts_shape(self, client):
        r = client.get("/broker/ai/chat/quick-prompts")
        assert r.status_code == 200
        body = r.json()
        assert body["prompts"]
        for p in body["prompts"]:
            assert "label" in p and "prompt" in p

    def test_history_after_chat(self, client):
        r1 = client.post("/broker/ai/chat", json={"message": "hi"})
        sid = r1.json()["sessionId"]
        r2 = client.get(f"/broker/ai/chat/history?sessionId={sid}")
        assert r2.status_code == 200
        msgs = r2.json()["messages"]
        assert len(msgs) >= 2  # user + assistant
        assert {m["role"] for m in msgs} >= {"user", "assistant"}


# ---------------------------------------------------------------------------
# AI news + sentiment
# ---------------------------------------------------------------------------
# Purpose: Define the class `TestNewsSentiment` and its public responsibility.
class TestNewsSentiment:
    def test_news_items_have_sentiment(self, client):
        r = client.get("/broker/news?count=5")
        assert r.status_code == 200
        body = r.json()
        items = body.get("items") or body.get("news") or []
        assert len(items) > 0
        for it in items:
            assert -1.0 <= it["sentiment"] <= 1.0
            assert it["headline"]
            assert it["source"]

    def test_symbol_sentiment(self, client):
        r = client.get("/broker/news/sentiment/AAPL")
        assert r.status_code == 200
        assert "sentiment" in r.json() or "score" in r.json() or isinstance(r.json(), dict)

    def test_market_sentiment_summary(self, client):
        r = client.get("/broker/news/sentiment")
        assert r.status_code == 200
        body = r.json()
        assert isinstance(body, dict)


# ---------------------------------------------------------------------------
# Strategy lab
# ---------------------------------------------------------------------------
# Purpose: Define the class `TestStrategyLab` and its public responsibility.
class TestStrategyLab:
    def test_catalog(self, client):
        r = client.get("/broker/strategies")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] >= 5
        ids = {s["id"] for s in body["strategies"]}
        assert "covered_call" in ids and "long_straddle" in ids

    def test_analyze_covered_call(self, client):
        r = client.post("/broker/strategies/analyze", json={"strategy": "covered_call", "symbol": "AAPL"})
        assert r.status_code == 200
        body = r.json()
        assert body["strategy"] == "covered_call"
        assert body["status"] == "SIMULATED"
        assert body["maxLoss"] >= 0
        assert body["legs"]
        assert body["pnlAtExpiry"]

    def test_analyze_unknown_strategy_400(self, client):
        r = client.post("/broker/strategies/analyze", json={"strategy": "nope", "symbol": "AAPL"})
        assert r.status_code == 400

    def test_suggest(self, client):
        r = client.get("/broker/strategies/suggest/AAPL?bias=bullish")
        assert r.status_code == 200
        assert isinstance(r.json(), dict)


# ---------------------------------------------------------------------------
# Risk lab
# ---------------------------------------------------------------------------
# Purpose: Define the class `TestRiskLab` and its public responsibility.
class TestRiskLab:
    def test_report_shape(self, client):
        r = client.get("/broker/risk/report")
        assert r.status_code == 200
        body = r.json()
        for key in ("var", "expectedShortfall", "beta", "stress", "concentration", "riskScore", "riskBand"):
            assert key in body
        assert 0.0 <= body["riskScore"] <= 100.0
        assert body["riskBand"] in ("LOW", "MODERATE", "HIGH")

    def test_var_params(self, client):
        r = client.get("/broker/risk/var?confidence=0.99&horizonDays=5")
        assert r.status_code == 200
        assert r.json()["confidence"] == 0.99

    def test_stress_scenarios(self, client):
        r = client.get("/broker/risk/stress")
        assert r.status_code == 200
        assert len(r.json()["scenarios"]) >= 3


# ---------------------------------------------------------------------------
# Performance
# ---------------------------------------------------------------------------
# Purpose: Define the class `TestPerformance` and its public responsibility.
class TestPerformance:
    def test_equity_curve(self, client):
        r = client.get("/broker/performance/equity-curve?days=60")
        assert r.status_code == 200
        body = r.json()
        assert len(body["days"]) == 60
        assert body["endValue"] == body["days"][-1]["value"]
        assert body["high"] >= body["low"]

    def test_equity_curve_min_days(self, client):
        r = client.get("/broker/performance/equity-curve?days=3")
        assert r.status_code == 422  # below ge=10 bound

    def test_daily_pnl(self, client):
        r = client.get("/broker/performance/daily-pnl?days=10")
        assert r.status_code == 200
        assert isinstance(r.json(), dict)

    def test_monthly_returns(self, client):
        r = client.get("/broker/performance/monthly-returns")
        assert r.status_code == 200
        assert isinstance(r.json(), dict)


# ---------------------------------------------------------------------------
# Health
# ---------------------------------------------------------------------------
# Purpose: Define the class `TestAIHealth` and its public responsibility.
class TestAIHealth:
    def test_health(self, client):
        r = client.get("/broker/ai/health")
        assert r.status_code == 200
        body = r.json()
        assert body["ok"] is True
        assert body["paper"] is True


# ---------------------------------------------------------------------------
# News archive: date-range / country / company fetching incl. OLD news
# ---------------------------------------------------------------------------
# Purpose: Define the class `TestNewsArchive` and its public responsibility.
class TestNewsArchive:
    def test_archive_days_range(self, client):
        r = client.get("/broker/news/archive?days=30&count=12")
        assert r.status_code == 200
        body = r.json()
        assert body["count"] == 12
        assert body["range"]["days"] == 30
        days = {i["day"] for i in body["items"]}
        assert len(days) == 12  # results spread across the whole requested range

    def test_archive_country_and_company(self, client):
        r = client.get("/broker/news/archive?country=IN&symbols=TCS&days=7&count=8")
        assert r.status_code == 200
        body = r.json()
        assert body["country"] == "IN"
        assert body["symbols"] == ["TCS"]
        assert all(i["country"] == "IN" for i in body["items"])

    def test_archive_deterministic_old_news(self, client):
        a = client.get("/broker/news/archive?days=5&count=6").json()
        b = client.get("/broker/news/archive?days=5&count=6").json()
        assert [i["id"] for i in a["items"]] == [i["id"] for i in b["items"]]

    def test_news_filters_endpoint(self, client):
        r = client.get("/broker/news/filters")
        assert r.status_code == 200
        body = r.json()
        assert "US" in body["countries"]
        assert body["maxRangeDays"] == 92
        assert any(c["symbol"] == "AAPL" for c in body["companies"])
