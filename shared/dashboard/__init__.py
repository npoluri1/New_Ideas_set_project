"""
Universal Dashboard — Real-Time Project Monitor for All 256+ Projects
=======================================================================
Complete dashboard with real-time streaming, order book, ticker,
agent activity, quantum results, robotics control, and project metrics.
"""

from __future__ import annotations

import json
import logging
import time
import uuid
from datetime import datetime
from typing import Any, Optional

from shared.orchestrator import engine, ProjectCategory
from shared.models import model_router, ALL_MODELS

logger = logging.getLogger(__name__)


def get_dashboard_home() -> dict:
    stats = engine.get_stats()
    return {
        "platform": "Universal AI Project Platform",
        "version": "3.0.0",
        "total_projects": stats["total_projects"],
        "total_agents": stats["total_agents"],
        "total_workflows": stats["total_workflows"],
        "total_robots": stats["total_robots"],
        "total_tools": stats["total_tools"],
        "categories": stats.get("categories", {}),
        "models_available": stats.get("models_available", {"free": 0, "premium": 0}),
        "vector_collections": stats.get("vector_collections", {}),
        "quantum_circuits": stats.get("quantum_circuits", {}),
    }


def get_projects_list(category: str = "", limit: int = 50, offset: int = 0) -> dict:
    if category:
        try:
            projects = engine.get_projects_by_category(ProjectCategory(category))
        except (ValueError, KeyError):
            projects = list(engine._projects.values())
    else:
        projects = list(engine._projects.values())

    total = len(projects)
    page = projects[offset:offset + limit]
    return {
        "projects": [
            {
                "name": p.name,
                "display_name": p.display_name,
                "description": p.description[:120],
                "category": p.category.value,
                "tech_stack": p.tech_stack,
                "agent_count": len(p.agents),
                "mcp_tools": len(p.mcp_tools),
                "workflows": len(p.workflows),
                "model_tier": p.model_tier.value,
                "use_quantum": p.use_quantum,
                "use_robotics": p.use_robotics,
                "use_rag": p.use_rag,
            }
            for p in page
        ],
        "total": total,
        "limit": limit,
        "offset": offset,
        "category": category or "all",
    }


def get_project_detail(name: str) -> Optional[dict]:
    spec = engine.get_project(name)
    if not spec:
        return None
    return {
        "spec": {
            "name": spec.name,
            "display_name": spec.display_name,
            "description": spec.description,
            "category": spec.category.value,
            "tech_stack": spec.tech_stack,
            "agents": spec.agents,
            "workflows": spec.workflows,
            "mcp_tools": spec.mcp_tools,
            "rag_collections": spec.rag_collections,
            "quantum_algorithms": spec.quantum_algorithms,
            "robot_types": spec.robot_types,
            "model_tier": spec.model_tier.value,
            "use_quantum": spec.use_quantum,
            "use_robotics": spec.use_robotics,
            "use_rag": spec.use_rag,
            "requires_realtime": spec.requires_realtime,
        },
    }


def get_models_info() -> dict:
    from shared.models import FREE_MODELS, PREMIUM_MODELS
    return {
        "free": [{"name": m.name, "provider": m.provider.value, "context_window": m.context_window,
                   "capabilities": m.capabilities} for m in FREE_MODELS.values()],
        "premium": [{"name": m.name, "provider": m.provider.value, "context_window": m.context_window,
                     "capabilities": m.capabilities} for m in PREMIUM_MODELS.values()],
    }


def generate_html_dashboard() -> str:
    home = get_dashboard_home()
    stats = engine.get_stats()
    total = home["total_projects"]
    agents = home["total_agents"]
    tools = home["total_tools"]
    cats = home.get("categories", {})

    categories_html = "".join(
        f'<div class="stat-box"><div class="cat-label cat-{c}">{c.upper()}</div><div class="cat-count">{count}</div></div>'
        for c, count in sorted(cats.items()) if count > 0
    )

    projects = get_projects_list(limit=100)["projects"]
    projects_html = "".join(
        f'<div class="proj-row"><span class="proj-dot"></span>'
        f'<span class="proj-name">{p["display_name"]}</span>'
        f'<span class="proj-cat cat-{p["category"]}">{p["category"]}</span>'
        f'<span class="proj-tech">{", ".join(p["tech_stack"][:2])}</span></div>'
        for p in projects
    )

    return f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>Universal AI Platform — {total} Projects</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;background:#0a0a0f;color:#e2e8f0}}
.hdr{{background:linear-gradient(135deg,#0f172a,#1e1b4b);padding:25px 35px;border-bottom:1px solid #1e293b}}
.hdr h1{{font-size:32px;background:linear-gradient(135deg,#60a5fa,#a78bfa,#f472b6);-webkit-background-clip:text;-webkit-text-fill-color:transparent}}
.hdr .sub{{color:#64748b;font-size:14px;margin-top:4px}}
.stats{{display:grid;grid-template-columns:repeat(auto-fit,minmax(130px,1fr));gap:12px;padding:20px 35px}}
.stat-card{{background:#13131f;border:1px solid #1e293b;border-radius:12px;padding:18px;text-align:center}}
.stat-num{{font-size:38px;font-weight:bold;color:#60a5fa;font-variant-numeric:tabular-nums}}
.stat-lbl{{color:#64748b;font-size:11px;text-transform:uppercase;letter-spacing:1.5px;margin-top:4px}}
.bento{{display:grid;grid-template-columns:1fr 1fr;gap:20px;padding:0 35px 20px}}
.card{{background:#13131f;border:1px solid #1e293b;border-radius:16px;padding:22px}}
.card h2{{font-size:13px;color:#64748b;text-transform:uppercase;letter-spacing:2px;margin-bottom:16px}}
.cat-grid{{display:grid;grid-template-columns:1fr 1fr 1fr;gap:8px}}
.stat-box{{background:#0a0a0f;border:1px solid #1e293b;border-radius:8px;padding:12px;text-align:center}}
.cat-label{{font-size:10px;font-weight:600;letter-spacing:1px}}
.cat-count{{font-size:28px;font-weight:bold;margin-top:4px}}
.cat-ai{{color:#c084fc}} .cat-agent{{color:#4ade80}} .cat-quantum{{color:#34d399}}
.cat-robotics{{color:#60a5fa}} .cat-autonomous{{color:#fb923c}} .cat-finance{{color:#facc15}}
.cat-healthcare{{color:#f472b6}} .cat-agi{{color:#818cf8}} .cat-infrastructure{{color:#94a3b8}}
.cat-industry{{color:#fbbf24}} .cat-hybrid{{color:#a78bfa}} .cat-digital_twin{{color:#22d3ee}} .cat-cybersecurity{{color:#ef4444}} .cat-manufacturing{{color:#f97316}}
.project-table{{max-height:500px;overflow-y:auto}}
.proj-row{{display:flex;align-items:center;gap:10px;padding:8px 0;border-bottom:1px solid #1e293b;font-size:13px}}
.proj-dot{{width:6px;height:6px;border-radius:50%;background:#34d399;flex-shrink:0}}
.proj-name{{color:#e2e8f0;flex:1}}
.proj-cat{{font-size:10px;padding:2px 8px;border-radius:10px;font-weight:600}}
.proj-tech{{color:#475569;font-size:10px;max-width:150px;overflow:hidden;text-overflow:ellipsis;white-space:nowrap}}
.footer{{text-align:center;padding:30px;color:#334155;font-size:11px}}
@media(max-width:768px){{.bento{{grid-template-columns:1fr}}}}
</style></head><body>
<div class="hdr"><h1>Universal AI Project Platform</h1><div class="sub">{total} Projects · {agents} Agents · {tools} MCP Tools · Real-Time AI · Multi-Model</div></div>
<div class="stats">
<div class="stat-card"><div class="stat-num">{total}</div><div class="stat-lbl">Total Projects</div></div>
<div class="stat-card"><div class="stat-num">{agents}</div><div class="stat-lbl">AI Agents</div></div>
<div class="stat-card"><div class="stat-num">{tools}</div><div class="stat-lbl">MCP Tools</div></div>
<div class="stat-card"><div class="stat-num">{home['models_available']['free'] + home['models_available']['premium']}</div><div class="stat-lbl">AI Models</div></div>
<div class="stat-card"><div class="stat-num">{home['vector_collections'].get('total_vectors', 0)}</div><div class="stat-lbl">Vector DB Items</div></div>
<div class="stat-card"><div class="stat-num">{home['total_workflows']}</div><div class="stat-lbl">LangGraph WFs</div></div>
<div class="stat-card"><div class="stat-num">{home['total_robots']}</div><div class="stat-lbl">Robots</div></div>
<div class="stat-card"><div class="stat-num">{home['quantum_circuits'].get('total_circuits', 0) if isinstance(home['quantum_circuits'], dict) else 0}</div><div class="stat-lbl">Quantum Circuits</div></div>
</div>
<div class="bento">
<div class="card"><h2>Project Categories</h2><div class="cat-grid">{categories_html}</div></div>
<div class="card"><h2>All Projects ({total})</h2><div class="project-table">{projects_html}</div></div>
</div>
<div class="footer">Universal AI Project Platform v3.0 · {total} Projects · AI Agents · MCP · RAG · LangGraph · LangChain · Vector DB · Quantum Computing · Robotics · Real-Time</div>
</body></html>"""
