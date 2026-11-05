"""
Distributed Tracing — Track requests across agents, tools, and LLM calls.
Provides trace spans with timing, status, and metadata.
"""
# AUTO-DOCUMENTATION: logical comments: src/observability/tracing.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
# ── Guide mapping (Enterprise & Banking AI Implementation Guide) ─────────────
# #17 Observability → distributed spans across agents, tools, LLM calls
# #8 AI Gateway     → gateway process() emits traces via hooks
# #14 AI Graphs     → GraphEngine run checkpoints correlate with spans
# ─────────────────────────────────────────────────────────────────────────────

import time
import uuid
import logging
from typing import Any, Dict, List, Optional
from datetime import datetime

from pydantic import BaseModel, Field

log = logging.getLogger("tracing")


# Purpose: Define the class `TraceSpan` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TraceSpan(BaseModel):
    span_id: str = Field(default_factory=lambda: f"span_{uuid.uuid4().hex[:10]}")
    trace_id: str = ""
    parent_span_id: Optional[str] = None
    name: str = ""
    service: str = ""
    operation: str = ""
    status: str = "ok"
    start_time: float = 0.0
    end_time: float = 0.0
    duration_ms: float = 0.0
    attributes: Dict[str, Any] = {}
    events: List[Dict] = []
    error: str = ""


# Purpose: Define the class `Tracer` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class Tracer:
    def __init__(self):
        self._traces: Dict[str, List[TraceSpan]] = {}
        self._active_spans: Dict[str, TraceSpan] = {}
        self._completed_spans: List[TraceSpan] = []

    def start_trace(self, name: str, service: str = "ai_system", attributes: Dict = None) -> str:
        trace_id = f"trace_{uuid.uuid4().hex[:12]}"
        span = TraceSpan(
            trace_id=trace_id, name=name, service=service,
            operation=name, start_time=time.time(),
            attributes=attributes or {},
        )
        self._traces[trace_id] = [span]
        self._active_spans[trace_id] = span
        return trace_id

    def start_span(self, trace_id: str, name: str, parent_span_id: str = None,
                   service: str = "", attributes: Dict = None) -> Optional[str]:
        if trace_id not in self._traces:
            return None
        span = TraceSpan(
            trace_id=trace_id, parent_span_id=parent_span_id,
            name=name, service=service, operation=name,
            start_time=time.time(), attributes=attributes or {},
        )
        self._traces[trace_id].append(span)
        self._active_spans[span.span_id] = span
        return span.span_id

    def end_span(self, span_id: str, status: str = "ok", error: str = ""):
        span = self._active_spans.pop(span_id, None)
        if not span:
            return
        span.end_time = time.time()
        span.duration_ms = (span.end_time - span.start_time) * 1000
        span.status = status
        span.error = error
        self._completed_spans.append(span)

    def end_trace(self, trace_id: str):
        for span in self._traces.get(trace_id, []):
            if span.span_id in self._active_spans:
                self.end_span(span.span_id)

    async def trace(self, name: str, attributes: Dict = None) -> str:
        trace_id = self.start_trace(name, attributes=attributes or {})
        self.end_trace(trace_id)
        return trace_id

    def get_trace(self, trace_id: str) -> List[Dict]:
        return [s.model_dump() for s in self._traces.get(trace_id, [])]

    def get_recent(self, limit: int = 50) -> List[Dict]:
        return [s.model_dump() for s in self._completed_spans[-limit:]]

    def stats(self) -> Dict:
        return {
            "total_traces": len(self._traces),
            "total_spans": len(self._completed_spans),
            "avg_duration_ms": round(
                sum(s.duration_ms for s in self._completed_spans) / max(len(self._completed_spans), 1), 2
            ),
        }
