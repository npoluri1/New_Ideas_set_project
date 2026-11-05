"""
Agent Awareness — Contextual self-knowledge for AI agents.

An agent that is *aware* knows:
  1. WHO it is            — identity, role, model version, capabilities
  2. WHO it serves        — user identity, entitlements, region, language
  3. WHAT it may do       — permitted actions, forbidden actions, tool scope
  4. WHEN to stop         — escalation thresholds, uncertainty limits
  5. WHAT surrounds it    — policy version, compliance holds, system status

This module implements the `Agent Awareness` technology from the enterprise
implementation guide: it makes the agent's operating envelope explicit and
queryable, so agents refuse out-of-scope requests, escalate when uncertain,
and never act beyond their granted mandate.

Security rules applied here:
  - Never embed PII in awareness context; use references and masked handles.
  - Propagation of user context is strict: only entitlement *names* are passed,
    never raw account numbers, NRIC, or credentials.
  - Awareness is enforced per tenant and per session (no cross-tenant leakage).
"""
# AUTO-DOCUMENTATION: logical comments: src/core/awareness.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import time
import logging
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Set

from pydantic import BaseModel, ConfigDict, Field

log = logging.getLogger("awareness")


# Purpose: Define the class `AgentIdentity` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentIdentity(BaseModel):
    """Immutable facts about *who the agent is*.

    These values are set once at construction and must not be derived from
    user input (anti-spoofing). `capabilities` feeds the gateway's model
    routing; `model_version` ties every decision back to a reproducible artifact.
    """
    model_config = ConfigDict(protected_namespaces=())
    agent_id: str
    name: str = ""
    role: str = "subagent"
    organisation: str = "AI-Trading-Intelligence-System"
    model_version: str = "unknown"
    capabilities: List[str] = Field(default_factory=list)
    system_prompt_version: str = "1.0.0"
    created_at: str = ""


# Purpose: Define the class `UserContext` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class UserContext(BaseModel):
    """Minimal, entitlement-name-only view of the end user.

    Deliberately avoids PII: `user_ref` is an opaque handle (e.g. a hashed
    identifier), `entitlements` are role names, and `region` drives the
    jurisdiction-specific rules the agent must honour.
    """
    user_ref: str = "anonymous"
    tenant_id: str = "default"
    entitlements: List[str] = Field(default_factory=list)
    region: str = "ap-southeast-1"
    language: str = "en"
    risk_tier: str = "low"
    session_id: str = ""


# Purpose: Define the class `ScopePolicy` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ScopePolicy(BaseModel):
    """Declarative description of what the agent is allowed to do.

    `allowed_actions` / `forbidden_actions` are matched against the agent's
    tool names so the enforcement layer has a single source of truth. The
    `read_only` flag is the strongest guardrail: it makes all writes illegal.
    """
    read_only: bool = False
    allowed_actions: List[str] = Field(default_factory=list)
    forbidden_actions: List[str] = Field(default_factory=list)
    allowed_data_sources: List[str] = Field(default_factory=list)
    blocked_data_sources: List[str] = Field(default_factory=list)
    max_confidence_gap: float = 0.4
    escalation_channel: str = "human_supervisor"


# Purpose: Define the class `AwarenessContext` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
@dataclass
class AwarenessContext:
    """Fully assembled, read-only awareness bundle handed to an agent.

    This object is serialisable so it can be checkpointed with the workflow
    state and replayed during audits. Every field is derived from the three
    sources above and validated by `AgentAwarenessEngine.assert_scope`.
    """
    identity: AgentIdentity
    user: UserContext
    scope: ScopePolicy
    policy_version: str = "1.0.0"
    compliance_holds: List[str] = field(default_factory=list)
    system_status: Dict[str, Any] = field(default_factory=dict)
    knowledge_cutoff: str = ""
    session_budget_remaining: Dict[str, float] = field(default_factory=dict)
    constraints: List[str] = field(default_factory=list)

    def to_prompt_fragment(self) -> str:
        """Render a prompt-safe summary of the agent's operating envelope.

        The output is deliberately declarative ("You are ...", "You MAY ...",
        "You MUST NOT ...") so it can be injected verbatim into a system prompt
        without leaking raw identifiers.
        """
        lines = [
            f"You are {self.identity.role} agent '{self.identity.name}' (v{self.system_prompt_version}).",
            f"Organisation: {self.identity.organisation} | Region: {self.user.region} | Risk tier: {self.user.risk_tier}.",
        ]
        if self.scope.read_only:
            lines.append("You are READ-ONLY. You MUST NOT perform any write action.")
        if self.scope.allowed_actions:
            lines.append(f"You MAY use: {', '.join(self.scope.allowed_actions)}.")
        if self.scope.forbidden_actions:
            lines.append(f"You MUST NOT use: {', '.join(self.scope.forbidden_actions)}.")
        if self.scope.blocked_data_sources:
            lines.append(f"You MUST NOT read from: {', '.join(self.scope.blocked_data_sources)}.")
        if self.compliance_holds:
            lines.append("Compliance holds in effect: " + "; ".join(self.compliance_holds) + ".")
        lines.append(f"If uncertain or confidence is low, escalate to: {self.scope.escalation_channel}.")
        return "\n".join(lines)


# Purpose: Define the class `AwarenessDecision` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AwarenessDecision(BaseModel):
    """Outcome of a scope check.

    `verdict` is one of ``allow``, ``deny``, ``escalate``; `reasons` records the
    exact policy clauses that produced the decision so guardrail logs are auditable.
    """
    verdict: str = "allow"
    action: str = ""
    reasons: List[str] = Field(default_factory=list)
    timestamp: str = ""


# Purpose: Define the class `AgentAwarenessEngine` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AgentAwarenessEngine:
    """Central enforcement point for agent awareness.

    Responsibilities (aligned with the guide's Agent Awareness section):
      #1  Define the agent's identity, role, and constraints
      #2  Attach explicit user context and entitlements
      #3  Make permitted vs forbidden actions explicit and checkable
      #4  Trigger escalation when the agent is out of scope or low confidence
      #7  Propagate user context securely without leaking PII in prompts
      #9  Make the agent aware of time, region, and applicable regulations
      #16 Expose which data the agent is allowed to see
    """

    def __init__(
        self,
        org: str = "AI-Trading-Intelligence-System",
        region: str = "ap-southeast-1",
        max_escalation_depth: int = 3,
        enabled: bool = True,
    ):
        self._org = org
        self._default_region = region
        self._max_escalation_depth = max_escalation_depth
        self._enabled = enabled
        # Per-tenant registry of scope policies keyed by (tenant_id, role).
        self._policies: Dict[str, ScopePolicy] = {}
        # Global compliance holds that apply to every agent until lifted.
        self._compliance_holds: Set[str] = set()
        self._decisions: List[AwarenessDecision] = []

    # ── Policy management ────────────────────────────────────────────────────
    def register_policy(self, tenant_id: str, role: str, policy: ScopePolicy) -> None:
        """Register a scope policy for a (tenant, role) pair.

        Registry acts as the single source of truth for agent permissions,
        satisfying "align agent permissions with least privilege" and
        "keep agent roles and responsibilities in one place."
        """
        self._policies[f"{tenant_id}:{role}"] = policy
        log.info("[awareness] policy registered tenant=%s role=%s", tenant_id, role)

    def get_policy(self, tenant_id: str, role: str) -> ScopePolicy:
        """Return the effective policy, falling back to a permissive default."""
        return self._policies.get(f"{tenant_id}:{role}", ScopePolicy())

    def add_compliance_hold(self, hold: str) -> None:
        """Add a compliance hold (e.g. account freeze) that blocks actions."""
        self._compliance_holds.add(hold)
        log.warning("[awareness] compliance hold active: %s", hold)

    def clear_compliance_hold(self, hold: str) -> None:
        """Remove a previously applied compliance hold."""
        self._compliance_holds.discard(hold)

    # ── Context construction ─────────────────────────────────────────────────
    def build_context(
        self,
        identity: AgentIdentity,
        user: UserContext,
        system_status: Optional[Dict[str, Any]] = None,
    ) -> AwarenessContext:
        """Assemble the full awareness bundle for an agent run."""
        scope = self.get_policy(user.tenant_id, identity.role)
        return AwarenessContext(
            identity=identity,
            user=user,
            scope=scope,
            policy_version="1.0.0",
            compliance_holds=sorted(self._compliance_holds),
            system_status=system_status or {},
            session_budget_remaining={"steps": 10.0, "cost_usd": 0.5},
        )

    # ── Enforcement ──────────────────────────────────────────────────────────
    def assert_scope(self, ctx: AwarenessContext, action: str) -> AwarenessDecision:
        """Decide whether an action is allowed for the given awareness context.

        Decision order (fail-closed):
          1. compliance holds  → deny (a freeze overrides everything)
          2. forbidden list    → deny
          3. read_only flag    → deny for non-read actions
          4. allowlist         → allow only if present (when allowlist non-empty)
          5. otherwise         → allow
        """
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        reasons: List[str] = []

        # 1. Compliance holds (guide #15: awareness of freezes / special statuses).
        if self._compliance_holds:
            reasons.append(f"compliance hold active: {','.join(sorted(self._compliance_holds))}")
            return self._record(AwarenessDecision(verdict="deny", action=action, reasons=reasons, timestamp=ts))

        # 2. Explicit forbiddance always wins (guide #3: know what is forbidden).
        if action in ctx.scope.forbidden_actions:
            reasons.append(f"action '{action}' is explicitly forbidden")
            return self._record(AwarenessDecision(verdict="deny", action=action, reasons=reasons, timestamp=ts))

        # 3. Read-only agents never mutate (guide #39: guardrails by risk tier).
        if ctx.scope.read_only and not action.startswith("read_") and action not in ("respond", "summarise", "analyze"):
            reasons.append("agent is read-only; write actions are denied")
            return self._record(AwarenessDecision(verdict="deny", action=action, reasons=reasons, timestamp=ts))

        # 4. Allowlist mode: when populated, only listed actions are permitted
        #    (guide #2: least-privilege tool access).
        if ctx.scope.allowed_actions and action not in ctx.scope.allowed_actions:
            reasons.append(f"action '{action}' not in allowed_actions allowlist")
            return self._record(AwarenessDecision(verdict="deny", action=action, reasons=reasons, timestamp=ts))

        reasons.append("action within declared scope")
        return self._record(AwarenessDecision(verdict="allow", action=action, reasons=reasons, timestamp=ts))

    def should_escalate(self, ctx: AwarenessContext, confidence: float) -> AwarenessDecision:
        """Decide whether a low-confidence result should be escalated to a human.

        The `max_confidence_gap` defines how far below 1.0 confidence triggers
        escalation (guide #4: agents must know when to hand off to a human).
        """
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if confidence < (1.0 - ctx.scope.max_confidence_gap):
            return self._record(AwarenessDecision(
                verdict="escalate",
                action="final_answer",
                reasons=[f"confidence {confidence:.2f} below escalation threshold"],
                timestamp=ts,
            ))
        return self._record(AwarenessDecision(verdict="allow", action="final_answer", reasons=["confidence acceptable"], timestamp=ts))

    def _record(self, decision: AwarenessDecision) -> AwarenessDecision:
        """Log every decision; this feeds audit logs and guardrail dashboards."""
        self._decisions.append(decision)
        if decision.verdict != "allow":
            log.info("[awareness] %s: %s -> %s (%s)", decision.action, decision.verdict, decision.reasons)
        return decision

    def stats(self) -> Dict[str, Any]:
        """Return operational statistics for health dashboards (guide #23)."""
        verdicts: Dict[str, int] = {}
        for d in self._decisions:
            verdicts[d.verdict] = verdicts.get(d.verdict, 0) + 1
        return {
            "enabled": self._enabled,
            "policies": len(self._policies),
            "compliance_holds": sorted(self._compliance_holds),
            "decisions": len(self._decisions),
            "verdicts": verdicts,
        }
