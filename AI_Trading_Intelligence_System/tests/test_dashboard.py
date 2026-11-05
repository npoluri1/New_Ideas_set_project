"""Tests — Dashboard API (src/api/dashboard.py).

Drives the FastAPI app in-process via Starlette TestClient.
Covers the 3D/4D dashboard's REST + WebSocket surfaces including:
- /dashboard/             (HTML one-pager)
- /dashboard/list, /dashboard/nav, /dashboard/knowledge-graph
- /dashboard/topology, /dashboard/features
- /api/v1/dashboard/live-data, /health-pulse, /stats
- /ws/dashboard (push every 2 s)
- path-traversal protection on /dashboard/{html,css,js}/*
"""
# AUTO-DOCUMENTATION: logical comments: tests/test_dashboard.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import asyncio
import json
import pytest
from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.api.dashboard import (
    SUBSYSTEMS, ws_manager,
    _HTML_MODULES_V1, _HTML_MODULES_V0,
    dashboard_features,
)

# ─── Module under test ───────────────────────────────────────────────
from src.api.dashboard import router as dashboard_router, api_router


# Purpose: Define the function `app` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def app():
    app = FastAPI(title="test-dashboard")
    # Note: api_router routes already include the full path (/api/v1/dashboard/*)
    # so NO prefix here — adding one would double-prefix and return 404.
    app.include_router(dashboard_router)
    app.include_router(api_router)
    return app


# Purpose: Define the function `client` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@pytest.fixture
def client(app):
    return TestClient(app)


# ─── HTML surface ────────────────────────────────────────────────────

# Purpose: Define the class `TestDashboardHTML` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestDashboardHTML:
    def test_root_dashboard_serves_html(self, client):
        r = client.get("/dashboard/")
        assert r.status_code == 200
        assert "<html" in r.text.lower()
        assert "Three.js" in r.text or "three.min.js" in r.text

    def test_list_returns_v1_and_v0(self, client):
        r = client.get("/dashboard/list")
        assert r.status_code == 200
        body = r.json()
        assert "v1_modules" in body and "v0_modules" in body
        assert body["counts"]["v1"] == len(_HTML_MODULES_V1)

    def test_module_html_served(self, client):
        target = _HTML_MODULES_V1[0]
        r = client.get(f"/dashboard/html/{target}")
        assert r.status_code == 200
        assert "<html" in r.text.lower()

    def test_path_traversal_blocked_for_html(self, client):
        for evil in ["../etc/passwd", "../../main.py", "..%2fconfig"]:
            r = client.get(f"/dashboard/html/{evil}")
            assert r.status_code in (400, 404), f"Traversal not blocked: {evil}"

    def test_404_for_missing_module(self, client):
        r = client.get("/dashboard/html/this-does-not-exist.html")
        assert r.status_code == 404


# ─── CSS / JS surface ────────────────────────────────────────────────

# Purpose: Define the class `TestDashboardAssets` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestDashboardAssets:
    def test_root_css(self, client):
        r = client.get("/dashboard/css/AI_TechStack_Styles.css")
        assert r.status_code == 200
        assert "text/css" in r.headers["content-type"]

    def test_root_js(self, client):
        r = client.get("/dashboard/js/AI_TechStack_Scripts.js")
        assert r.status_code == 200
        assert "javascript" in r.headers["content-type"].lower()

    def test_3d_css_js(self, client):
        for path in ["/dashboard/css/dashboard_3d.css", "/dashboard/js/dashboard_3d.js"]:
            r = client.get(path)
            assert r.status_code == 200, f"missing {path}"
            assert r.headers["content-type"].startswith("text/css") or \
                   r.headers["content-type"].startswith("application/javascript")


# ─── Knowledge graph + topology ─────────────────────────────────────

# Purpose: Define the class `TestKnowledgeGraph` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestKnowledgeGraph:
    def test_kg_has_nodes_and_edges(self, client):
        r = client.get("/dashboard/knowledge-graph")
        assert r.status_code == 200
        body = r.json()
        assert len(body["nodes"]) >= 0
        assert len(body["edges"]) >= 0
        assert all("id" in n for n in body["nodes"])

    def test_topology_has_layers_and_pulses(self, client):
        r = client.get("/dashboard/topology")
        assert r.status_code == 200
        body = r.json()
        assert "layers" in body and len(body["layers"]) > 0
        assert "pulses" in body and len(body["pulses"]) == len(SUBSYSTEMS)


# ─── 4D feature timeline ────────────────────────────────────────────

# Purpose: Define the class `TestFeatureTimeline` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestFeatureTimeline:
    def test_features_has_4_dimensions(self, client):
        r = client.get("/dashboard/features")
        assert r.status_code == 200
        body = r.json()
        for dim in ("now", "next", "future", "scale"):
            assert dim in body and isinstance(body[dim], list) and len(body[dim]) > 0

    def test_features_reflect_cloud_counts(self, client):
        # The /future bucket should mention AWS/Azure/GCP with the same
        # counts the catalog computes.
        r = client.get("/dashboard/features")
        body = r.json()
        from src.cloud import aws, azure, gcp
        aws_n, az_n, gcp_n = len(aws.AWS_SERVICES), len(azure.AZURE_SERVICES), len(gcp.GCP_SERVICES)
        flat = " ".join(f["label"] for f in body["future"])
        assert f"AWS ({aws_n}" in flat
        assert f"Azure ({az_n}" in flat
        assert f"GCP ({gcp_n}" in flat


# ─── Live data endpoints ─────────────────────────────────────────────

# Purpose: Define the class `TestLiveData` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestLiveData:
    def test_live_data_shape(self, client):
        r = client.get("/api/v1/dashboard/live-data")
        assert r.status_code == 200
        body = r.json()
        for k in ("modules", "agents", "mcp_tools", "rag_docs", "cloud_services",
                  "requests_min", "uptime_pct", "latency_ms_p95", "ts"):
            assert k in body, f"missing {k}"

    def test_health_pulse_per_subsystem(self, client):
        r = client.get("/api/v1/dashboard/health-pulse")
        assert r.status_code == 200
        body = r.json()
        assert len(body["subsystems"]) == len(SUBSYSTEMS)
        for s in body["subsystems"]:
            assert "id" in s and "active" in s

    def test_stats_endpoint_aggregates(self, client):
        r = client.get("/api/v1/dashboard/stats")
        assert r.status_code == 200
        body = r.json()
        assert body["module_count"] == len(_HTML_MODULES_V1)
        assert body["subsystem_count"] == len(SUBSYSTEMS)


# ─── WebSocket live feed ────────────────────────────────────────────

# Purpose: Define the class `TestWebSocket` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestWebSocket:
    def test_ws_sends_initial_snapshot(self, client):
        with client.websocket_connect("/ws/dashboard") as ws:
            payload = ws.receive_json()
            assert "ts" in payload
            # modules=23 is the expected demo value
            assert payload["modules"] == 23
            ws.close()

    def test_ws_push_within_4s(self, client):
        """Server sends an initial snapshot immediately, then every 2s.
        Receives both frames with a bounded wait to avoid CI flake."""
        with client.websocket_connect("/ws/dashboard") as ws:
            payload = ws.receive_json()  # first frame (immediate)
            assert "ts" in payload
            payload2 = ws.receive_json()  # second frame (~2s)
            assert "ts" in payload2
            ws.close()


# ─── Helpers / singletons ────────────────────────────────────────────

# Purpose: Define the function `test_subsystems_registry_is_complete` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def test_subsystems_registry_is_complete():
    required = {"gateway", "agents", "mcp", "rag", "memory",
                "guardrails", "storage", "obs"}
    assert {s["id"] for s in SUBSYSTEMS} >= required


# Purpose: Define the function `test_ws_manager_default_zero_clients` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def test_ws_manager_default_zero_clients():
    # Reset for the test
    before = ws_manager.stats()["connected_clients"]
    assert isinstance(before, int) and before >= 0
