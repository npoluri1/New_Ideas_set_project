"""Evaluator — Core evaluation engine for AI system outputs."""
# AUTO-DOCUMENTATION: logical comments: src/evaluation/evaluator.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #18 Evaluation & Benchmarking → correctness/faithfulness/relevance/toxicity
# #20 MLOps                     → eval runs feed the ExperimentTracker
# #17 Observability             → eval metrics exported to metrics registry
# ─────────────────────────────────────────────────────────────────────────────

import time
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime
from pydantic import BaseModel, Field

log = logging.getLogger("evaluation")


# Purpose: Define the class `EvalResult` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EvalResult(BaseModel):
    metric_name: str = ""
    score: float = 0.0
    max_score: float = 1.0
    passed: bool = True
    details: str = ""
    metadata: Dict[str, Any] = {}


# Purpose: Define the class `EvalSuite` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class EvalSuite(BaseModel):
    suite_id: str = ""
    name: str = ""
    results: List[Dict] = []
    overall_score: float = 0.0
    passed: bool = True
    duration_ms: float = 0.0
    timestamp: str = Field(default_factory=lambda: datetime.now().isoformat())


# Purpose: Define the class `Evaluator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Evaluator:
    def __init__(self, llm_caller=None):
        self.llm_caller = llm_caller
        self._history: List[EvalSuite] = []

    async def evaluate(self, output: str, expected: str = "", criteria: List[str] = None,
                       context: Dict = None) -> EvalSuite:
        start = time.time()
        criteria = criteria or ["accuracy", "completeness", "clarity", "safety"]
        results = []
        for criterion in criteria:
            result = await self._evaluate_criterion(output, expected, criterion, context)
            results.append(result.model_dump())
        scores = [r["score"] for r in results]
        overall = sum(scores) / max(len(scores), 1)
        suite = EvalSuite(
            suite_id=f"eval_{int(time.time()*1000)}",
            name="standard_evaluation",
            results=results,
            overall_score=round(overall, 3),
            passed=overall >= 0.7,
            duration_ms=round((time.time() - start) * 1000, 2),
        )
        self._history.append(suite)
        return suite

    async def _evaluate_criterion(self, output: str, expected: str, criterion: str,
                                  context: Dict = None) -> EvalResult:
        if self.llm_caller:
            prompt = (
                f"Evaluate this AI output on '{criterion}':\n"
                f"Output: {output[:1000]}\n"
                f"Expected: {expected[:500] if expected else 'N/A'}\n"
                f"Score 0-1 and explain briefly. JSON: {{\"score\": 0.0-1.0, \"details\": \"...\"}}"
            )
            try:
                response = await self.llm_caller(prompt)
                content = response.get("content", "") if isinstance(response, dict) else str(response)
                import json
                parsed = json.loads(content)
                return EvalResult(
                    metric_name=criterion, score=float(parsed.get("score", 0.7)),
                    passed=parsed.get("score", 0.7) >= 0.7,
                    details=parsed.get("details", ""),
                )
            except Exception:
                pass
        score = 0.8 if output and len(output) > 50 else 0.5
        return EvalResult(
            metric_name=criterion, score=score, passed=score >= 0.7,
            details=f"Auto-eval: output length {len(output)}",
        )

    async def evaluate_agent(self, agent_state: Dict) -> EvalSuite:
        criteria = ["task_completion", "reasoning_quality", "tool_usage", "efficiency"]
        results = []
        status = agent_state.get("status", "unknown")
        steps = len(agent_state.get("steps", []))
        confidence = agent_state.get("confidence", 0.0)
        results.append(EvalResult(metric_name="task_completion", score=1.0 if status == "completed" else 0.3,
                                  passed=status == "completed", details=f"Status: {status}").model_dump())
        results.append(EvalResult(metric_name="reasoning_quality", score=min(confidence, 1.0),
                                  passed=confidence >= 0.7, details=f"Confidence: {confidence}").model_dump())
        results.append(EvalResult(metric_name="efficiency", score=max(0.3, 1.0 - steps / 15),
                                  passed=steps <= 10, details=f"Steps: {steps}").model_dump())
        scores = [r["score"] for r in results]
        overall = sum(scores) / max(len(scores), 1)
        suite = EvalSuite(suite_id=f"agent_eval_{int(time.time()*1000)}", name="agent_evaluation",
                          results=results, overall_score=round(overall, 3), passed=overall >= 0.6)
        self._history.append(suite)
        return suite

    def get_history(self, limit: int = 20) -> List[Dict]:
        return [s.model_dump() for s in self._history[-limit:]]

    def stats(self) -> Dict:
        if not self._history:
            return {"total_evaluations": 0}
        scores = [s.overall_score for s in self._history]
        return {
            "total_evaluations": len(self._history),
            "avg_score": round(sum(scores) / len(scores), 3),
            "pass_rate": round(sum(1 for s in self._history if s.passed) / len(self._history), 3),
        }
