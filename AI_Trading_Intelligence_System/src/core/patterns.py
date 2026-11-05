"""
AI Design Patterns — Approved catalog + runtime registry.

The guide's AI Design Patterns section requires teams to choose patterns by
task, document trade-offs, and keep a single source of truth. This module
provides:

  - ``PATTERN_CATALOG``: a curated, documented list of the enterprise-approved
    patterns with applicability notes (the "choose by task" decision aid).
  - ``PatternRegistry``: a runtime registry that only permits patterns on the
    allowlist — unknown patterns are rejected, and every activation is logged
    so the architecture decision record can be audited (#49).

Patterns in this catalog map directly to concrete modules in this repo:
  - ``rag``            → src/rag/pipeline.py
  - ``react``          → src/core/react_engine.py
  - ``plan_execute``   → src/agents/planner_agent.py + src/alternatives/agent_loops.py
  - ``reflection``     → src/agents/critic_agent.py
  - ``tool_use``       → src/mcp/ + src/mcp/tools/
  - ``guardrails``     → src/core/guardrails/pipeline.py
  - ``memory``         → src/core/memory/store.py
  - ``multi_model``    → src/llm/provider.py (MultiProvider)
"""
# AUTO-DOCUMENTATION: logical comments: src/core/patterns.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

log = logging.getLogger("patterns")


# Purpose: Define the class `PatternDefinition` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PatternDefinition(BaseModel):
    """Metadata describing one approved AI design pattern."""
    name: str
    category: str = "general"                 # reasoning | retrieval | orchestration | safety | ops
    description: str = ""
    when_to_use: str = ""
    risks: str = ""
    implementation_refs: List[str] = Field(default_factory=list)   # repo file paths
    requires_human_oversight: bool = False


# Purpose: Define the class `PatternActivation` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PatternActivation(BaseModel):
    """Record of a pattern being used at runtime (audit trail, guide #24)."""
    pattern: str
    context: str = ""
    outcome: str = ""
    timestamp: str = ""


# Catalog — the enterprise-approved pattern set with decision guidance.
# Category groupings follow the guide's "choose the pattern based on the task".
PATTERN_CATALOG: List[PatternDefinition] = [
    PatternDefinition(
        name="rag",
        category="retrieval",
        description="Retrieve relevant context, then augment the prompt and generate a grounded answer.",
        when_to_use="Answers must be grounded in current, organisation-owned documents (policies, product data).",
        risks="Retrieved context can inject content; requires access control and sanitisation.",
        implementation_refs=["src/rag/pipeline.py"],
    ),
    PatternDefinition(
        name="react",
        category="reasoning",
        description="Reason → Act (tool call) → Observe loop until a final answer is produced.",
        when_to_use="Tasks requiring external information plus multi-step reasoning.",
        risks="Runaway loops; action allowlist and budgets required.",
        implementation_refs=["src/core/react_engine.py", "src/agents/base_agent.py"],
    ),
    PatternDefinition(
        name="chain_of_thought",
        category="reasoning",
        description="Prompt the model to reason step-by-step before answering.",
        when_to_use="Mathematical, logical, or multi-step reasoning tasks.",
        risks="Verbosity and token cost; may leak internal reasoning to users.",
        implementation_refs=["src/llm/prompt_templates/chain_of_thought.py"],
    ),
    PatternDefinition(
        name="tree_of_thought",
        category="reasoning",
        description="Explore multiple reasoning branches and evaluate them to pick the best path.",
        when_to_use="Complex planning where a single chain may go down a dead end.",
        risks="High compute cost; branch explosion.",
        implementation_refs=["src/llm/prompt_templates/tree_of_thought.py"],
    ),
    PatternDefinition(
        name="self_consistency",
        category="reasoning",
        description="Sample several reasoning paths and select the majority answer.",
        when_to_use="Accuracy-critical reasoning where variance between samples is high.",
        risks="Multiple LLM calls per query; cost multiplies.",
        implementation_refs=["src/llm/prompt_templates/self_consistency.py"],
    ),
    PatternDefinition(
        name="reflection",
        category="reasoning",
        description="A critic reviews the primary output and feeds corrections back.",
        when_to_use="Quality-sensitive text/output that benefits from self-critique.",
        risks="Extra latency; critic can over-correct.",
        implementation_refs=["src/agents/critic_agent.py"],
    ),
    PatternDefinition(
        name="plan_execute",
        category="orchestration",
        description="Plan the full task first, then execute steps in order.",
        when_to_use="Complex multi-step tasks with known sub-tasks.",
        risks="Plan can go stale when the environment changes mid-execution.",
        implementation_refs=["src/agents/planner_agent.py", "src/alternatives/agent_loops.py"],
    ),
    PatternDefinition(
        name="tool_use",
        category="orchestration",
        description="Expose well-schematized tools/functions for the model to invoke.",
        when_to_use="Any capability the model cannot perform natively (queries, writes, lookups).",
        risks="Tool arguments must be validated; tool output is untrusted input.",
        implementation_refs=["src/mcp/protocol.py", "src/mcp/tools/"],
    ),
    PatternDefinition(
        name="human_in_the_loop",
        category="safety",
        description="Insert an explicit human approval gate at high-impact decisions.",
        when_to_use="Transfers, account changes, credit decisions, any irreversible action.",
        risks="Latency; requires a reliable approval channel.",
        implementation_refs=["src/core/graph_engine.py", "src/core/awareness.py"],
        requires_human_oversight=True,
    ),
    PatternDefinition(
        name="multi_model",
        category="resilience",
        description="Route across several model providers with fallback ordering.",
        when_to_use="High availability requirements; vendor risk mitigation.",
        risks="Behavioural differences between providers need evaluation.",
        implementation_refs=["src/llm/provider.py"],
    ),
    PatternDefinition(
        name="gateway_proxy",
        category="safety",
        description="Centralize authN, rate limiting, guardrails, and routing in a gateway.",
        when_to_use="Enterprise AI exposure with multiple consumers.",
        risks="Single point of failure if not HA.",
        implementation_refs=["src/core/gateway.py"],
    ),
    PatternDefinition(
        name="guardrails",
        category="safety",
        description="Enforce input/output safety policies around every model call.",
        when_to_use="Always — mandatory cross-cutting control.",
        risks="Over-blocking legitimate traffic if thresholds are mis-tuned.",
        implementation_refs=["src/core/guardrails/pipeline.py"],
    ),
    PatternDefinition(
        name="retry_circuit_breaker",
        category="resilience",
        description="Retry transient failures with backoff and trip a breaker on persistent ones.",
        when_to_use="Calls to unreliable external providers.",
        risks="Retries must respect idempotency.",
        implementation_refs=["src/core/gateway.py", "src/core/loops.py"],
    ),
    PatternDefinition(
        name="memory",
        category="orchestration",
        description="Persist and recall task-relevant state across turns.",
        when_to_use="Multi-turn conversations and long workflows.",
        risks="Memory retention must honour privacy; scope per user.",
        implementation_refs=["src/core/memory/store.py"],
    ),
    PatternDefinition(
        name="checkpointing",
        category="resilience",
        description="Persist workflow state so runs survive restarts.",
        when_to_use="Long-running agent/graph workflows.",
        risks="Checkpoints may capture sensitive state — protect them.",
        implementation_refs=["src/workflows/state.py", "src/core/graph_engine.py"],
    ),
    PatternDefinition(
        name="compensation",
        category="resilience",
        description="Reverse partial side effects when a multi-step flow fails.",
        when_to_use="Flows with external side effects that may partially succeed.",
        risks="Compensation actions must also be idempotent.",
        implementation_refs=["src/core/graph_engine.py"],
    ),
    PatternDefinition(
        name="graceful_degradation",
        category="resilience",
        description="Fall back to simpler behaviour (rules, cached answers, human) on failure.",
        when_to_use="User-facing AI where availability matters.",
        risks="Fallback quality must be monitored.",
        implementation_refs=["src/core/gateway.py", "src/llm/provider.py"],
    ),
    PatternDefinition(
        name="output_schema",
        category="integration",
        description="Constrain model output to a validated schema before use.",
        when_to_use="Any output consumed by downstream systems.",
        risks="Schema failures must have a safe default.",
        implementation_refs=["src/core/guardrails/pipeline.py"],
    ),
]


# Purpose: Define the class `PatternRegistry` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class PatternRegistry:
    """Runtime gatekeeper for AI design patterns.

    Only allowlisted patterns may be activated. Every activation is recorded
    so the architecture decision log stays complete and auditable.
    """

    def __init__(self, allowlist: Optional[List[str]] = None):
        self._allowlist: set = set(allowlist or [p.name for p in PATTERN_CATALOG])
        self._catalog: Dict[str, PatternDefinition] = {p.name: p for p in PATTERN_CATALOG}
        self._activations: List[PatternActivation] = []

    def list_catalog(self) -> List[PatternDefinition]:
        """Return the full documented catalog for discovery/UI."""
        return list(self._catalog.values())

    def is_approved(self, pattern: str) -> bool:
        """Return True when the pattern is on the enterprise allowlist."""
        return pattern in self._allowlist and pattern in self._catalog

    def get(self, pattern: str) -> Optional[PatternDefinition]:
        """Return pattern metadata, or None when unknown."""
        return self._catalog.get(pattern)

    def activate(self, pattern: str, context: str = "", outcome: str = "") -> PatternActivation:
        """Record a pattern activation — denied unless the pattern is approved.

        Raises ``ValueError`` for unapproved patterns so callers fail loudly
        (fail-closed governance).
        """
        if not self.is_approved(pattern):
            raise ValueError(f"pattern '{pattern}' is not on the enterprise allowlist")
        activation = PatternActivation(
            pattern=pattern,
            context=context,
            outcome=outcome,
            timestamp=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        )
        self._activations.append(activation)
        log.info("[patterns] activated=%s context=%s", pattern, context)
        return activation

    def stats(self) -> Dict[str, Any]:
        """Return registry statistics for governance dashboards (guide #49)."""
        counts: Dict[str, int] = {}
        for a in self._activations:
            counts[a.pattern] = counts.get(a.pattern, 0) + 1
        return {
            "approved_patterns": len(self._allowlist),
            "activations": len(self._activations),
            "activation_counts": counts,
        }
