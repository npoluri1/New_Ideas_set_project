"""Evaluation API Routes — Run evaluations and benchmarks."""
# AUTO-DOCUMENTATION: logical comments: src/api/evaluations.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import Any, Dict, List, Optional
from datetime import datetime

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/evaluations", tags=["evaluations"])

_evaluator = None
_benchmarks = None


# Purpose: Define the function `init_eval_routes` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def init_eval_routes(evaluator, benchmarks):
    global _evaluator, _benchmarks
    _evaluator = evaluator
    _benchmarks = benchmarks


# Purpose: Define the class `EvalRequest` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EvalRequest(BaseModel):
    output: str
    expected: str = ""
    criteria: List[str] = []


# Purpose: Define the async function `evaluate_output` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/evaluate")
async def evaluate_output(req: EvalRequest):
    if not _evaluator:
        return {"status": "error", "message": "Evaluator not initialized"}
    result = await _evaluator.evaluate(req.output, req.expected, req.criteria)
    return {"status": "success", **result.model_dump(), "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `run_benchmark` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.post("/benchmark/{name}")
async def run_benchmark(name: str):
    if not _benchmarks:
        return {"status": "error", "message": "Benchmarks not initialized"}
    result = await _benchmarks.run_benchmark(name)
    return {"status": "success", **result, "timestamp": datetime.now().isoformat()}


# Purpose: Define the async function `list_benchmarks` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/benchmarks")
async def list_benchmarks():
    if not _benchmarks:
        return {"benchmarks": []}
    return _benchmarks.stats()


# Purpose: Define the async function `eval_history` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/history")
async def eval_history():
    if not _evaluator:
        return {"history": []}
    return {"history": _evaluator.get_history()}


# Purpose: Define the async function `eval_stats` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@router.get("/stats")
async def eval_stats():
    if not _evaluator:
        return {"stats": {}}
    return _evaluator.stats()
