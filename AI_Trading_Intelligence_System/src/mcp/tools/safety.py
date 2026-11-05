"""
Safety MCP Tools — Guardrail-aware utilities for agent tool use.

These tools give agents safe, read-only access to the platform's own safety
and analytics subsystems, and demonstrate the "tool results are untrusted
input" pattern:

  - validate_text       → run the input guardrail pipeline on a message
  - pii_mask            → mask PII (NRIC, cards, phones, emails) in text
  - token_estimate      → estimate token usage for a text payload
  - memory_recall       → recall (optionally filtered) memories for a user
  - pattern_check       → confirm whether an AI design pattern is approved

Design notes:
  - These are reference tools with no side effects, suitable for agents that
    need to *check* before acting (guide: guardrails applied to every agent).
  - Handlers are plain sync functions; the registry awaits them uniformly.
"""
# AUTO-DOCUMENTATION: logical comments: src/mcp/tools/safety.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import logging
from typing import Any, Dict, Optional

log = logging.getLogger("mcp_safety")


async def validate_text(text: str = "") -> Dict[str, Any]:
    """Run the enterprise guardrail pipeline over ``text`` (read-only check)."""
    try:
        from src.core.guardrails.pipeline import GuardrailPipeline
        pipeline = GuardrailPipeline()
        result = await pipeline.validate_input(text, "mcp_tool")
        passed = result.get("passed", False) if isinstance(result, dict) else False
        return {
            "passed": passed,
            "reason": result.get("results", []) if isinstance(result, dict) else str(result),
        }
    except Exception as exc:
        return {"passed": False, "error": str(exc)}


def pii_mask(text: str = "") -> Dict[str, Any]:
    """Mask PII in ``text``; returns both masked and detected-count views."""
    try:
        from src.core.guardrails.pipeline import PIIDetector
        detector = PIIDetector(mask=True)
        result = detector.check(text)
        details = getattr(result, "details", {}) or {}
        findings = details.get("findings", [])
        masked = details.get("masked_text", text)
        return {
            "masked_text": masked,
            "findings": len(findings),
            "pii_types": [f["type"] for f in findings],
            "detected": len(findings) > 0,
        }
    except Exception as exc:
        return {"masked_text": text, "error": str(exc)}


def token_estimate(text: str = "") -> Dict[str, Any]:
    """Estimate token count for ``text`` (4 chars ≈ 1 token heuristic)."""
    if not text:
        return {"tokens": 0, "chars": 0}
    return {"tokens": max(1, len(text) // 4), "chars": len(text)}


def memory_recall(user_ref: str = "", limit: int = 5) -> Dict[str, Any]:
    """Recall recent memories for a user through the shared memory manager."""
    try:
        from src.core.memory.store import MemoryManager
        memory = MemoryManager()
        items = memory.recall(user_ref or "anonymous", limit=int(limit))
        return {"count": len(items), "items": items}
    except Exception as exc:
        return {"error": str(exc)}


def pattern_check(pattern: str = "") -> Dict[str, Any]:
    """Check whether an AI design pattern is on the enterprise allowlist."""
    try:
        from src.core.patterns import PatternRegistry
        registry = PatternRegistry()
        key = pattern.strip().lower().replace("_", "_")
        approved = registry.is_approved(key)
        meta = registry.get(key)
        return {
            "pattern": key,
            "approved": approved,
            "category": meta.category if meta else None,
            "requires_human_oversight": meta.requires_human_oversight if meta else None,
        }
    except Exception as exc:
        return {"pattern": pattern, "approved": False, "error": str(exc)}


# Purpose: Define the function `register_safety_tools` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def register_safety_tools(registry) -> None:
    """Register all safety tools into the given ``ToolRegistry``."""
    registry.register(
        name="validate_text",
        description="Run guardrail input validation over a text message.",
        handler=validate_text,
        input_schema={"properties": {"text": "str"}, "required": ["text"]},
        owner="security",
        risk_tier="low",
        idempotent=True,
        tags=["safety", "read-only"],
    )
    registry.register(
        name="pii_mask",
        description="Mask personally identifiable information in text.",
        handler=pii_mask,
        input_schema={"properties": {"text": "str"}, "required": ["text"]},
        owner="security",
        risk_tier="low",
        idempotent=True,
        tags=["safety", "read-only"],
    )
    registry.register(
        name="token_estimate",
        description="Estimate token usage for a text payload.",
        handler=token_estimate,
        input_schema={"properties": {"text": "str"}},
        owner="platform",
        risk_tier="low",
        idempotent=True,
        tags=["cost", "read-only"],
    )
    registry.register(
        name="memory_recall",
        description="Recall recent memories for a user (scoped to that user).",
        handler=memory_recall,
        input_schema={"properties": {"user_ref": "str", "limit": "int"}},
        owner="platform",
        risk_tier="medium",
        idempotent=True,
        tags=["memory", "read-only"],
    )
    registry.register(
        name="pattern_check",
        description="Check whether an AI design pattern is enterprise-approved.",
        handler=pattern_check,
        input_schema={"properties": {"pattern": "str"}, "required": ["pattern"]},
        owner="governance",
        risk_tier="low",
        idempotent=True,
        tags=["governance", "read-only"],
    )
