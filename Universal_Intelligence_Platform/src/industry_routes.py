"""
industry_routes.py — Universal Industry Command Center v4.0.0
Generic FastAPI router for all 30 industry verticals.
Features real-time simulation, WebSocket streaming, and dynamic data generation.
"""

import os, json, uuid, time, random, asyncio, math
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
from fastapi import APIRouter, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import BaseModel

from industries.industry_config import (
    INDUSTRIES_CONFIG, INDUSTRY_BY_ID, FEATURE_TEMPLATES,
    get_all_industries, get_industry, get_industry_feature_ids,
    TOTAL_FEATURES, TOTAL_INDUSTRIES
)

router = APIRouter(tags=["industry-command-center"])

# ─── Simulated State ────────────────────────────────────────────────────────

_industry_state: Dict[str, Dict] = {}
_feature_data_cache: Dict[str, Any] = {}
_active_websockets: Dict[str, List[WebSocket]] = {}

# ─── Pydantic Models ────────────────────────────────────────────────────────

class IndustryRequest(BaseModel):
    industry_id: str
    category_id: Optional[str] = None
    feature_id: Optional[str] = None
    parameters: Optional[Dict[str, Any]] = None

class FeatureActionRequest(BaseModel):
    industry_id: str
    feature_id: str
    action: str = "execute"
    parameters: Optional[Dict[str, Any]] = None

class DashboardQuery(BaseModel):
    industry_ids: Optional[List[str]] = None
    metrics: Optional[List[str]] = None
    time_range: str = "24h"

# ─── Real-Time Data Simulation Engine ───────────────────────────────────────

class IndustryDataSimulator:
    """Generates realistic simulated data for any industry feature."""

    # Domain-specific data patterns
    METRIC_PATTERNS = {
        "devops": {"base": 85, "variance": 15, "trend": 0.02, "unit": "%"},
        "saas": {"base": 72, "variance": 20, "trend": 0.05, "unit": "%"},
        "crm": {"base": 65, "variance": 25, "trend": 0.03, "unit": "%"},
        "cms": {"base": 78, "variance": 12, "trend": 0.01, "unit": "%"},
        "blockchain": {"base": 50, "variance": 30, "trend": 0.08, "unit": "pts"},
        "data_engineering": {"base": 80, "variance": 18, "trend": 0.04, "unit": "%"},
        "project_management": {"base": 70, "variance": 20, "trend": 0.02, "unit": "%"},
        "hr": {"base": 68, "variance": 22, "trend": 0.03, "unit": "%"},
        "legal": {"base": 75, "variance": 15, "trend": 0.01, "unit": "%"},
        "industry_custom": {"base": 70, "variance": 20, "trend": 0.03, "unit": "%"},
    }

    @staticmethod
    def generate_metric(industry_id: str, feature_name: str, timestamp: float = None) -> Dict:
        ts = timestamp or time.time()
        pattern = IndustryDataSimulator.METRIC_PATTERNS.get(industry_id, {"base": 70, "variance": 20, "trend": 0.03, "unit": "%"})
        # Sine wave + noise for realistic fluctuation
        base = pattern["base"]
        variance = pattern["variance"]
        trend = pattern["trend"]
        noise = random.gauss(0, variance * 0.3)
        wave = math.sin(ts * 0.1) * variance * 0.2
        trend_val = (ts % 86400) / 86400 * trend * 100
        value = base + wave + noise + trend_val
        value = max(0, min(100, value))
        return {
            "value": round(value, 2),
            "unit": pattern["unit"],
            "min": round(max(0, base - variance), 2),
            "max": round(min(100, base + variance), 2),
            "target": round(base + 10, 2),
            "trend": "up" if trend > 0 else "stable",
            "timestamp": datetime.now().isoformat(),
        }

    @staticmethod
    def generate_chart_data(industry_id: str, feature_name: str, points: int = 24) -> Dict:
        ts = time.time()
        labels = []
        values = []
        for i in range(points):
            t = ts - (points - i) * 300  # 5-min intervals
            pattern = IndustryDataSimulator.METRIC_PATTERNS.get(industry_id, {"base": 70, "variance": 20, "trend": 0.03})
            noise = random.gauss(0, pattern["variance"] * 0.2)
            wave = math.sin(t * 0.05) * pattern["variance"] * 0.3
            val = pattern["base"] + wave + noise
            labels.append(datetime.fromtimestamp(t).strftime("%H:%M"))
            values.append(round(max(0, min(100, val)), 2))
        return {
            "labels": labels,
            "datasets": [{"label": feature_name, "data": values, "color": INDUSTRY_BY_ID.get(industry_id, (None,None,None,"#3b82f6"))[3]}],
            "summary": {"current": values[-1], "average": round(sum(values)/len(values), 2), "min": round(min(values), 2), "max": round(max(values), 2)},
            "timestamp": datetime.now().isoformat(),
        }

    @staticmethod
    def generate_stream_event(industry_id: str, feature_name: str) -> Dict:
        event_types = {
            "devops": ["build_completed", "deploy_started", "test_passed", "alert_triggered", "pipeline_synced", "container_scaled"],
            "saas": ["tenant_provisioned", "subscription_upgraded", "feature_flag_toggled", "webhook_delivered", "api_rate_limited"],
            "crm": ["lead_captured", "deal_updated", "email_sent", "ticket_created", "call_logged", "meeting_scheduled"],
            "cms": ["content_published", "media_uploaded", "comment_posted", "seo_audited", "version_committed"],
            "blockchain": ["tx_confirmed", "block_mined", "contract_deployed", "governance_voted", "bridge_transferred"],
            "data_engineering": ["pipeline_executed", "data_validated", "model_trained", "alert_fired", "schema_evolved"],
            "project_management": ["task_completed", "sprint_updated", "milestone_reached", "risk_identified", "budget_updated"],
            "hr": ["application_received", "offer_sent", "onboarding_started", "review_completed", "leave_approved"],
            "legal": ["contract_signed", "matter_updated", "deadline_approaching", "compliance_checked", "document_filed"],
            "industry_custom": ["sensor_reading", "equipment_checked", "safety_alert", "maintenance_scheduled", "quality_tested"],
        }
        events = event_types.get(industry_id, event_types["devops"])
        event = random.choice(events)
        severity = random.choice(["info", "info", "info", "warning", "success"])
        return {
            "event": event,
            "severity": severity,
            "message": f"{feature_name}: {event.replace('_', ' ').title()}",
            "source": f"{industry_id}/{feature_name}",
            "metadata": {"latency_ms": round(random.uniform(1, 200), 1), "node": f"node-{random.randint(1, 10)}"},
            "timestamp": datetime.now().isoformat(),
        }

    @staticmethod
    def generate_table_data(industry_id: str, feature_name: str, rows: int = 10) -> Dict:
        columns = ["id", "name", "status", "priority", "owner", "created", "updated"]
        statuses = ["active", "pending", "completed", "failed", "in_progress"]
        priorities = ["critical", "high", "medium", "low"]
        owners = ["team-alpha", "team-beta", "team-gamma", "auto", "system"]
        data = []
        for i in range(rows):
            data.append({
                "id": f"{feature_name[:8]}-{uuid.uuid4().hex[:6]}",
                "name": f"{feature_name.replace('_', ' ').title()} Item {i+1}",
                "status": random.choice(statuses),
                "priority": random.choice(priorities),
                "owner": random.choice(owners),
                "created": (datetime.now() - timedelta(hours=random.randint(1, 720))).isoformat(),
                "updated": (datetime.now() - timedelta(minutes=random.randint(1, 1440))).isoformat(),
            })
        return {"columns": columns, "rows": data, "total": random.randint(rows, rows * 20), "page": 1, "per_page": rows}

    @staticmethod
    def generate_gauge_data(industry_id: str, feature_name: str) -> Dict:
        val = random.uniform(30, 98)
        return {
            "value": round(val, 1),
            "min": 0, "max": 100,
            "thresholds": {"warning": 70, "critical": 90},
            "status": "healthy" if val < 70 else "warning" if val < 90 else "critical",
            "label": feature_name.replace("_", " ").title(),
            "timestamp": datetime.now().isoformat(),
        }

    @staticmethod
    def generate_alert_data(industry_id: str, feature_name: str) -> Dict:
        alerts = [
            {"level": "critical", "message": f"High error rate detected in {feature_name}", "action_required": True},
            {"level": "warning", "message": f"Performance degradation in {feature_name}", "action_required": False},
            {"level": "info", "message": f"Scheduled maintenance for {feature_name}", "action_required": False},
            {"level": "success", "message": f"{feature_name} operating normally", "action_required": False},
        ]
        alert = random.choice(alerts)
        return {**alert, "id": f"alert_{uuid.uuid4().hex[:8]}", "timestamp": datetime.now().isoformat(), "acknowledged": False}

    @staticmethod
    def generate_workflow_data(industry_id: str, feature_name: str) -> Dict:
        stages = ["queued", "in_progress", "review", "approved", "completed"]
        steps = random.randint(3, 7)
        return {
            "workflow_id": f"wf_{uuid.uuid4().hex[:8]}",
            "name": feature_name.replace("_", " ").title(),
            "stages": [{"name": s, "status": random.choice(["completed", "in_progress", "pending"]), "assignee": f"user-{random.randint(1,20)}"} for s in stages[:steps]],
            "current_stage": random.choice(stages[:3]),
            "progress": round(random.uniform(10, 95), 1),
            "timestamp": datetime.now().isoformat(),
        }

    @staticmethod
    def generate_toggle_data(industry_id: str, feature_name: str) -> Dict:
        return {
            "enabled": random.choice([True, True, True, False]),
            "rollout_percentage": random.choice([0, 25, 50, 75, 100]),
            "target_audience": random.choice(["all", "beta", "enterprise", "internal"]),
            "environments": {"production": random.choice([True, False]), "staging": True, "development": True},
            "timestamp": datetime.now().isoformat(),
        }

    @staticmethod
    def generate_for_feature(industry_id: str, category_id: str, feature_id: str, feature_info: Dict) -> Any:
        """Generate appropriate data based on feature type."""
        ftype = feature_info.get("type", "metric")
        name = feature_info.get("name", feature_id)

        generators = {
            "metric": lambda: IndustryDataSimulator.generate_metric(industry_id, name),
            "chart": lambda: IndustryDataSimulator.generate_chart_data(industry_id, name),
            "stream": lambda: IndustryDataSimulator.generate_stream_event(industry_id, name),
            "table": lambda: IndustryDataSimulator.generate_table_data(industry_id, name),
            "gauge": lambda: IndustryDataSimulator.generate_gauge_data(industry_id, name),
            "alert": lambda: IndustryDataSimulator.generate_alert_data(industry_id, name),
            "workflow": lambda: IndustryDataSimulator.generate_workflow_data(industry_id, name),
            "toggle": lambda: IndustryDataSimulator.generate_toggle_data(industry_id, name),
            "dashboard": lambda: {
                "widgets": [IndustryDataSimulator.generate_metric(industry_id, f"{name}_kpi_{i}") for i in range(4)],
                "charts": [IndustryDataSimulator.generate_chart_data(industry_id, f"{name}_chart_{i}", 12) for i in range(2)],
                "alerts": [IndustryDataSimulator.generate_alert_data(industry_id, f"{name}_alert")],
                "timestamp": datetime.now().isoformat(),
            },
            "editor": lambda: {"content": f"# {name}\n\nSimulated content for {name}.\n\n## Configuration\n- Status: Active\n- Mode: Production\n- Last Updated: {datetime.now().isoformat()}", "format": "markdown", "editable": True},
            "calendar": lambda: {"events": [{"title": f"{name} Event {i+1}", "date": (datetime.now() + timedelta(days=random.randint(0, 30))).isoformat(), "type": random.choice(["meeting", "deadline", "milestone", "release"])} for i in range(5)]},
            "report": lambda: {"title": f"{name} Report", "generated": datetime.now().isoformat(), "sections": [{"heading": "Executive Summary", "content": f"Analysis of {name} shows positive trends across key metrics."}, {"heading": "Details", "content": f"Comprehensive review of {name} performance and recommendations."}], "pages": random.randint(3, 25)},
            "test": lambda: {"total": random.randint(50, 500), "passed": random.randint(40, 490), "failed": random.randint(0, 10), "skipped": random.randint(0, 5), "coverage": round(random.uniform(65, 98), 1), "duration_s": round(random.uniform(10, 300), 1)},
            "diff": lambda: {"changes": [{"file": f"config/{feature_id}.tf", "action": random.choice(["add", "modify", "delete"]), "lines_added": random.randint(1, 50), "lines_removed": random.randint(0, 20)} for _ in range(random.randint(1, 8))], "summary": f"{random.randint(1, 8)} files changed"},
        }
        gen = generators.get(ftype, generators["metric"])
        result = gen()
        if isinstance(result, dict):
            result["feature_type"] = ftype
            result["feature_name"] = name
            result["industry"] = industry_id
            result["category"] = category_id
        return result


# ─── API Endpoints ──────────────────────────────────────────────────────────

@router.get("/api/v1/industries")
async def list_industries():
    """List all 30 industry verticals with summary info."""
    industries = get_all_industries()
    return {
        "status": "success",
        "total_industries": TOTAL_INDUSTRIES,
        "total_features": TOTAL_FEATURES,
        "industries": industries,
        "version": "4.0.0",
        "timestamp": datetime.now().isoformat(),
    }

@router.get("/api/v1/industries/{industry_id}")
async def get_industry_detail(industry_id: str):
    """Get full detail for an industry including all categories and features."""
    industry = get_industry(industry_id)
    if not industry:
        raise HTTPException(status_code=404, detail=f"Industry '{industry_id}' not found. Available: {list(INDUSTRY_BY_ID.keys())}")
    return {
        "status": "success",
        "industry": industry,
        "total_features": sum(len(cat["features"]) for cat in industry["categories"].values()),
        "timestamp": datetime.now().isoformat(),
    }

@router.get("/api/v1/industries/{industry_id}/features")
async def get_industry_features(industry_id: str):
    """Get all feature IDs for an industry."""
    features = get_industry_feature_ids(industry_id)
    if not features:
        raise HTTPException(status_code=404, detail=f"Industry '{industry_id}' not found")
    return {
        "status": "success",
        "industry": industry_id,
        "total": len(features),
        "features": features,
        "timestamp": datetime.now().isoformat(),
    }

@router.get("/api/v1/industries/{industry_id}/{category_id}")
async def get_category_detail(industry_id: str, category_id: str):
    """Get detail for a specific category within an industry."""
    industry = get_industry(industry_id)
    if not industry:
        raise HTTPException(status_code=404, detail=f"Industry '{industry_id}' not found")
    if category_id not in industry["categories"]:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found in '{industry_id}'")
    return {
        "status": "success",
        "industry": industry_id,
        "category": industry["categories"][category_id],
        "timestamp": datetime.now().isoformat(),
    }

@router.post("/api/v1/industries/{industry_id}/{category_id}/{feature_id}/data")
async def get_feature_data(industry_id: str, category_id: str, feature_id: str):
    """Get simulated real-time data for a specific feature."""
    industry = get_industry(industry_id)
    if not industry:
        raise HTTPException(status_code=404, detail=f"Industry '{industry_id}' not found")
    if category_id not in industry["categories"]:
        raise HTTPException(status_code=404, detail=f"Category '{category_id}' not found")
    cat = industry["categories"][category_id]
    # Find feature by ID (generated from name)
    feature_info = cat["features"].get(feature_id)
    if not feature_info:
        # Try fuzzy match
        for fid, finfo in cat["features"].items():
            if feature_id.lower() in fid.lower() or fid.lower() in feature_id.lower():
                feature_info = finfo
                feature_id = fid
                break
    if not feature_info:
        raise HTTPException(status_code=404, detail=f"Feature '{feature_id}' not found in '{category_id}'")
    data = IndustryDataSimulator.generate_for_feature(industry_id, category_id, feature_id, feature_info)
    return {"status": "success", "data": data, "timestamp": datetime.now().isoformat()}

@router.post("/api/v1/industries/execute")
async def execute_feature_action(req: FeatureActionRequest):
    """Execute an action on any industry feature."""
    industry = get_industry(req.industry_id)
    if not industry:
        raise HTTPException(status_code=404, detail=f"Industry '{req.industry_id}' not found")

    # Find the feature across all categories
    feature_info = None
    found_category = None
    for cat_id, cat in industry["categories"].items():
        if req.feature_id in cat["features"]:
            feature_info = cat["features"][req.feature_id]
            found_category = cat_id
            break
    if not feature_info:
        raise HTTPException(status_code=404, detail=f"Feature '{req.feature_id}' not found in '{req.industry_id}'")

    data = IndustryDataSimulator.generate_for_feature(req.industry_id, found_category, req.feature_id, feature_info)
    return {
        "status": "success",
        "action": req.action,
        "industry": req.industry_id,
        "category": found_category,
        "feature": req.feature_id,
        "result": data,
        "execution_id": f"exec_{uuid.uuid4().hex[:8]}",
        "timestamp": datetime.now().isoformat(),
    }

@router.post("/api/v1/industries/dashboard")
async def get_dashboard_data(req: DashboardQuery):
    """Get aggregated dashboard data across multiple industries."""
    industry_ids = req.industry_ids or [ind[0] for ind in INDUSTRIES_CONFIG[:6]]  # Default: first 6
    dashboards = []
    for iid in industry_ids:
        industry = get_industry(iid)
        if not industry:
            continue
        # Sample data from first 3 categories
        sample_data = {}
        for cat_id, cat in list(industry["categories"].items())[:3]:
            sample_features = list(cat["features"].items())[:3]
            sample_data[cat_id] = {
                "name": cat["name"],
                "features": {fid: IndustryDataSimulator.generate_for_feature(iid, cat_id, fid, finfo)
                            for fid, finfo in sample_features}
            }
        dashboards.append({
            "industry": iid,
            "name": industry["name"],
            "icon": industry["icon"],
            "color": industry["color"],
            "categories": sample_data,
        })
    return {
        "status": "success",
        "dashboards": dashboards,
        "time_range": req.time_range,
        "timestamp": datetime.now().isoformat(),
    }

@router.get("/api/v1/industries/realtime/stream")
async def get_realtime_stream(industry_id: str = "devops", count: int = 10):
    """Get a batch of simulated real-time events for an industry."""
    industry = get_industry(industry_id)
    if not industry:
        raise HTTPException(status_code=404, detail=f"Industry '{industry_id}' not found")

    events = []
    for _ in range(min(count, 50)):
        # Pick a random category and feature
        cat_id = random.choice(list(industry["categories"].keys()))
        cat = industry["categories"][cat_id]
        feat_id, feat_info = random.choice(list(cat["features"].items()))
        event = IndustryDataSimulator.generate_stream_event(industry_id, feat_info["name"])
        event["category"] = cat_id
        event["feature"] = feat_id
        events.append(event)

    events.sort(key=lambda x: x["timestamp"])
    return {
        "status": "success",
        "industry": industry_id,
        "events": events,
        "count": len(events),
        "timestamp": datetime.now().isoformat(),
    }

@router.get("/api/v1/industries/stats")
async def get_global_stats():
    """Get global statistics across all industries."""
    stats = {
        "total_industries": TOTAL_INDUSTRIES,
        "total_features": TOTAL_FEATURES,
        "categories_per_industry": {},
        "feature_type_distribution": {},
        "realtime_feature_count": 0,
        "industry_summaries": [],
    }
    for ind in INDUSTRIES_CONFIG:
        iid, name, icon, color, categories = ind
        cat_count = len(categories)
        feat_count = sum(len(cat[3]) for cat in categories)
        stats["categories_per_industry"][iid] = cat_count
        stats["industry_summaries"].append({"id": iid, "name": name, "features": feat_count, "categories": cat_count})

        industry = get_industry(iid)
        if industry:
            for cat_id, cat in industry["categories"].items():
                for fid, finfo in cat["features"].items():
                    ftype = finfo.get("type", "metric")
                    stats["feature_type_distribution"][ftype] = stats["feature_type_distribution"].get(ftype, 0) + 1
                    if finfo.get("realtime"):
                        stats["realtime_feature_count"] += 1

    stats["non_realtime_features"] = stats["total_features"] - stats["realtime_feature_count"]
    return {"status": "success", "stats": stats, "version": "4.0.0", "timestamp": datetime.now().isoformat()}


# ─── WebSocket Real-Time Hub ────────────────────────────────────────────────

@router.websocket("/ws/industries/{industry_id}")
async def industry_websocket(websocket: WebSocket, industry_id: str):
    """WebSocket endpoint for real-time industry data streaming."""
    await websocket.accept()
    industry = get_industry(industry_id)
    if not industry:
        await websocket.send_json({"error": f"Industry '{industry_id}' not found"})
        await websocket.close()
        return

    # Register connection
    if industry_id not in _active_websockets:
        _active_websockets[industry_id] = []
    _active_websockets[industry_id].append(websocket)

    try:
        # Send initial state
        await websocket.send_json({
            "type": "connected",
            "industry": industry_id,
            "name": industry["name"],
            "total_features": sum(len(cat["features"]) for cat in industry["categories"].values()),
            "timestamp": datetime.now().isoformat(),
        })

        # Stream real-time events
        while True:
            # Generate batch of events
            events = []
            for _ in range(random.randint(1, 3)):
                cat_id = random.choice(list(industry["categories"].keys()))
                cat = industry["categories"][cat_id]
                feat_id, feat_info = random.choice(list(cat["features"].items()))

                if feat_info.get("realtime"):
                    event = IndustryDataSimulator.generate_stream_event(industry_id, feat_info["name"])
                    event["category"] = cat_id
                    event["feature"] = feat_id
                    event["feature_type"] = feat_info.get("type", "metric")
                    events.append(event)

            if events:
                await websocket.send_json({
                    "type": "events",
                    "events": events,
                    "timestamp": datetime.now().isoformat(),
                })

            # Also send metric updates
            metric_cat = random.choice(list(industry["categories"].keys()))
            metric_feat = random.choice(list(industry["categories"][metric_cat]["features"].items()))
            metric_data = IndustryDataSimulator.generate_for_feature(
                industry_id, metric_cat, metric_feat[0], metric_feat[1]
            )
            await websocket.send_json({
                "type": "metric_update",
                "category": metric_cat,
                "feature": metric_feat[0],
                "data": metric_data,
                "timestamp": datetime.now().isoformat(),
            })

            # Wait before next batch (1-3 seconds)
            await asyncio.sleep(random.uniform(1, 3))

            # Check for incoming messages (client commands)
            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                cmd = json.loads(msg)
                if cmd.get("type") == "subscribe":
                    # Client wants specific feature data
                    feat_id = cmd.get("feature_id")
                    cat_id = cmd.get("category_id")
                    if cat_id and feat_id:
                        cat = industry["categories"].get(cat_id)
                        if cat:
                            finfo = cat["features"].get(feat_id)
                            if finfo:
                                data = IndustryDataSimulator.generate_for_feature(industry_id, cat_id, feat_id, finfo)
                                await websocket.send_json({
                                    "type": "subscribed_data",
                                    "category": cat_id,
                                    "feature": feat_id,
                                    "data": data,
                                    "timestamp": datetime.now().isoformat(),
                                })
                elif cmd.get("type") == "ping":
                    await websocket.send_json({"type": "pong", "timestamp": datetime.now().isoformat()})
            except asyncio.TimeoutError:
                pass

    except WebSocketDisconnect:
        _active_websockets[industry_id].remove(websocket)
    except Exception as e:
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except:
            pass
        if websocket in _active_websockets.get(industry_id, []):
            _active_websockets[industry_id].remove(websocket)


@router.websocket("/ws/industries/global/stream")
async def global_industry_stream(websocket: WebSocket):
    """WebSocket for streaming data across all industries simultaneously."""
    await websocket.accept()

    try:
        await websocket.send_json({
            "type": "connected",
            "mode": "global",
            "industries": [ind[0] for ind in INDUSTRIES_CONFIG],
            "total_features": TOTAL_FEATURES,
            "timestamp": datetime.now().isoformat(),
        })

        while True:
            # Pick random industry
            ind = random.choice(INDUSTRIES_CONFIG)
            iid = ind[0]
            industry = get_industry(iid)
            if not industry:
                continue

            cat_id = random.choice(list(industry["categories"].keys()))
            cat = industry["categories"][cat_id]
            feat_id, feat_info = random.choice(list(cat["features"].items()))

            event = IndustryDataSimulator.generate_stream_event(iid, feat_info["name"])
            event["industry"] = iid
            event["industry_name"] = ind[1]
            event["category"] = cat_id
            event["feature"] = feat_id

            await websocket.send_json({
                "type": "global_event",
                "event": event,
                "timestamp": datetime.now().isoformat(),
            })

            await asyncio.sleep(random.uniform(0.5, 2))

            try:
                msg = await asyncio.wait_for(websocket.receive_text(), timeout=0.1)
                cmd = json.loads(msg)
                if cmd.get("type") == "ping":
                    await websocket.send_json({"type": "pong", "timestamp": datetime.now().isoformat()})
            except asyncio.TimeoutError:
                pass

    except WebSocketDisconnect:
        pass
