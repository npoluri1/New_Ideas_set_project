"""Oil & Gas Industry API Routes"""
from fastapi import APIRouter, HTTPException, Query
from typing import Dict, List, Optional
from pydantic import BaseModel
import time

from .problems_db import (
    get_all_problems, get_problems_by_section, get_problem_by_id,
    search_problems, get_problems_by_severity, get_statistics, SECTIONS
)
from .ai_solver import AISolverEngine


router = APIRouter(prefix="/api/oilgas", tags=["Oil & Gas Industry"])
solver = AISolverEngine()


class SolveRequest(BaseModel):
    problem_id: str
    parameters: Optional[Dict] = None


class BatchSolveRequest(BaseModel):
    problem_ids: List[str]
    parameters: Optional[Dict] = None


@router.get("/stats")
async def get_industry_stats():
    """Get statistics about the Oil & Gas problems database."""
    stats = get_statistics()
    return {
        "status": "success",
        "data": stats,
        "sections_summary": [
            {
                "key": key,
                "name": section["name"],
                "problem_count": len(section["problems"]),
                "description": section["description"]
            }
            for key, section in SECTIONS.items()
        ]
    }


@router.get("/sections")
async def list_sections():
    """List all industry sections."""
    return {
        "status": "success",
        "sections": [
            {
                "key": key,
                "name": section["name"],
                "icon": section["icon"],
                "description": section["description"],
                "problem_count": len(section["problems"]),
                "categories": list(set(
                    p.get("category", "general") for p in section["problems"]
                ))
            }
            for key, section in SECTIONS.items()
        ]
    }


@router.get("/sections/{section_key}")
async def get_section(section_key: str):
    """Get details and problems for a specific section."""
    if section_key not in SECTIONS:
        raise HTTPException(status_code=404, detail=f"Section '{section_key}' not found")

    section = SECTIONS[section_key]
    problems = section["problems"]

    categories = {}
    for p in problems:
        cat = p.get("category", "general")
        if cat not in categories:
            categories[cat] = {"count": 0, "problems": []}
        categories[cat]["count"] += 1
        categories[cat]["problems"].append({
            "id": p["id"],
            "title": p["title"],
            "severity": p["severity"]
        })

    return {
        "status": "success",
        "section": {
            "key": section_key,
            "name": section["name"],
            "icon": section["icon"],
            "description": section["description"],
            "total_problems": len(problems),
            "categories": categories,
            "severity_distribution": {
                "critical": sum(1 for p in problems if p["severity"] == "critical"),
                "high": sum(1 for p in problems if p["severity"] == "high"),
                "medium": sum(1 for p in problems if p["severity"] == "medium"),
                "low": sum(1 for p in problems if p["severity"] == "low"),
            }
        }
    }


@router.get("/problems")
async def list_problems(
    section: Optional[str] = Query(None, description="Filter by section key"),
    severity: Optional[str] = Query(None, description="Filter by severity: critical, high, medium, low"),
    search: Optional[str] = Query(None, description="Search in title, description, category"),
    category: Optional[str] = Query(None, description="Filter by category"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0)
):
    """List problems with filtering, searching, and pagination."""
    if search:
        problems = search_problems(search)
    elif section:
        problems = get_problems_by_section(section)
    else:
        problems = get_all_problems()

    if severity:
        problems = [p for p in problems if p["severity"] == severity]

    if category:
        problems = [p for p in problems if p.get("category") == category]

    total = len(problems)
    problems = problems[offset:offset + limit]

    return {
        "status": "success",
        "total": total,
        "offset": offset,
        "limit": limit,
        "problems": [
            {
                "id": p["id"],
                "title": p["title"],
                "severity": p["severity"],
                "section": p.get("section", ""),
                "category": p.get("category", ""),
                "description": p["description"][:200] + "..." if len(p["description"]) > 200 else p["description"]
            }
            for p in problems
        ]
    }


@router.get("/problems/{problem_id}")
async def get_problem(problem_id: str):
    """Get detailed information about a specific problem."""
    problem = get_problem_by_id(problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail=f"Problem '{problem_id}' not found")

    return {
        "status": "success",
        "problem": problem
    }


@router.post("/solve")
async def solve_problem(request: SolveRequest):
    """AI-solve a specific problem with optional parameters."""
    problem = get_problem_by_id(request.problem_id)
    if not problem:
        raise HTTPException(status_code=404, detail=f"Problem '{request.problem_id}' not found")

    solution = solver.solve(problem, request.parameters)

    return {
        "status": "success",
        "solution": solution
    }


@router.post("/solve/batch")
async def solve_batch(request: BatchSolveRequest):
    """AI-solve multiple problems at once."""
    solutions = []
    errors = []

    for problem_id in request.problem_ids:
        problem = get_problem_by_id(problem_id)
        if problem:
            solution = solver.solve(problem, request.parameters)
            solutions.append(solution)
        else:
            errors.append({"problem_id": problem_id, "error": "Not found"})

    return {
        "status": "success",
        "solutions_count": len(solutions),
        "errors_count": len(errors),
        "solutions": solutions,
        "errors": errors
    }


@router.get("/realtime/{section_key}")
async def get_realtime_data(section_key: str):
    """Get simulated real-time data for a section."""
    if section_key not in SECTIONS:
        raise HTTPException(status_code=404, detail=f"Section '{section_key}' not found")

    section = SECTIONS[section_key]
    import random

    # Generate simulated real-time metrics
    metrics = []
    for i in range(min(5, len(section["problems"]))):
        problem = section["problems"][i]
        metrics.append({
            "problem_id": problem["id"],
            "title": problem["title"],
            "severity": problem["severity"],
            "status": random.choice(["MONITORING", "ALERT", "NORMAL", "CRITICAL"]),
            "value": round(random.uniform(0.1, 1.0), 3),
            "threshold": 0.75,
            "trend": random.choice(["increasing", "decreasing", "stable"]),
            "timestamp": time.time()
        })

    return {
        "status": "success",
        "section": section_key,
        "metrics": metrics,
        "overall_status": "OPERATIONAL",
        "timestamp": time.time()
    }


@router.get("/search")
async def search_all_problems(
    q: str = Query(..., min_length=2, description="Search query"),
    limit: int = Query(50, ge=1, le=200)
):
    """Search across all problems."""
    results = search_problems(q)[:limit]
    return {
        "status": "success",
        "query": q,
        "results_count": len(results),
        "results": [
            {
                "id": p["id"],
                "title": p["title"],
                "severity": p["severity"],
                "section": p.get("section", ""),
                "category": p.get("category", ""),
                "description": p["description"][:150] + "..." if len(p["description"]) > 150 else p["description"]
            }
            for p in results
        ]
    }


@router.get("/categories/{section_key}")
async def get_categories(section_key: str):
    """Get categories for a specific section."""
    if section_key not in SECTIONS:
        raise HTTPException(status_code=404, detail=f"Section '{section_key}' not found")

    section = SECTIONS[section_key]
    categories = {}
    for p in section["problems"]:
        cat = p.get("category", "general")
        if cat not in categories:
            categories[cat] = {"count": 0, "severities": {"critical": 0, "high": 0, "medium": 0, "low": 0}}
        categories[cat]["count"] += 1
        categories[cat]["severities"][p["severity"]] += 1

    return {
        "status": "success",
        "section": section_key,
        "categories": categories
    }


@router.get("/severity-summary")
async def get_severity_summary():
    """Get a summary of all problems by severity."""
    all_problems = get_all_problems()

    summary = {
        "critical": {"count": 0, "sections": {}},
        "high": {"count": 0, "sections": {}},
        "medium": {"count": 0, "sections": {}},
        "low": {"count": 0, "sections": {}}
    }

    for p in all_problems:
        sev = p["severity"]
        sec = p.get("section", "unknown")
        summary[sev]["count"] += 1
        if sec not in summary[sev]["sections"]:
            summary[sev]["sections"][sec] = 0
        summary[sev]["sections"][sec] += 1

    return {
        "status": "success",
        "total_problems": len(all_problems),
        "severity_summary": summary
    }


@router.get("/dashboard-data")
async def get_dashboard_data():
    """Get comprehensive data for the Oil & Gas dashboard."""
    stats = get_statistics()

    section_data = []
    for key, section in SECTIONS.items():
        problems = section["problems"]
        section_data.append({
            "key": key,
            "name": section["name"],
            "problem_count": len(problems),
            "critical_count": sum(1 for p in problems if p["severity"] == "critical"),
            "high_count": sum(1 for p in problems if p["severity"] == "high"),
            "categories": list(set(p.get("category", "general") for p in problems))
        })

    # Top critical problems
    critical_problems = [p for p in get_all_problems() if p["severity"] == "critical"][:10]

    return {
        "status": "success",
        "statistics": stats,
        "sections": section_data,
        "top_critical_problems": [
            {
                "id": p["id"],
                "title": p["title"],
                "section": p.get("section", ""),
                "category": p.get("category", ""),
                "description": p["description"][:100]
            }
            for p in critical_problems
        ],
        "total_sections": len(SECTIONS),
        "total_categories": stats["total_categories"]
    }
