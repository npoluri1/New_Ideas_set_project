# AUTO-DOCUMENTATION: logical comments: examples/23-agent-awareness/medium.py
# Purpose: Realistic agent awareness engine: identity + user context + scope policy,
#          fail-closed assert_scope with compliance holds, low-confidence escalation,
#          time/region/regulation injection into the prompt, and a JSONL decision
#          audit trail. Pure stdlib. Mirrors src/core/awareness.py.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import os
import time


# Purpose: Define the function `safe_remove` and its public responsibility.
def safe_remove(path):
    """Delete a file, retrying briefly to ride out transient Windows locks."""
    for _ in range(5):
        try:
            os.remove(path)
            return
        except FileNotFoundError:
            return
        except PermissionError:
            time.sleep(0.05)


# Purpose: Define the class `AgentIdentity` and its public responsibility.
class AgentIdentity:
    """Immutable facts about who the agent is; never derived from user input."""

    def __init__(self, agent_id, name, role, model_version, capabilities=None):
        self.agent_id = agent_id
        self.name = name
        self.role = role
        self.model_version = model_version
        self.capabilities = list(capabilities or [])


# Purpose: Define the class `UserContext` and its public responsibility.
class UserContext:
    """PII-free view of the end user: opaque reference + entitlement names only."""

    def __init__(self, user_ref, tenant_id, region, risk_tier="low", language="en",
                 entitlements=None):
        self.user_ref = user_ref
        self.tenant_id = tenant_id
        self.region = region
        self.risk_tier = risk_tier
        self.language = language
        self.entitlements = list(entitlements or [])


# Purpose: Define the class `ScopePolicy` and its public responsibility.
class ScopePolicy:
    """What the agent may do: read_only flag, allow/forbid lists, data sources."""

    def __init__(self, read_only=False, allowed_actions=None, forbidden_actions=None,
                 allowed_data_sources=None, blocked_data_sources=None,
                 max_confidence_gap=0.4, escalation_channel="human_supervisor"):
        self.read_only = read_only
        self.allowed_actions = list(allowed_actions or [])
        self.forbidden_actions = list(forbidden_actions or [])
        self.allowed_data_sources = list(allowed_data_sources or [])
        self.blocked_data_sources = list(blocked_data_sources or [])
        self.max_confidence_gap = max_confidence_gap
        self.escalation_channel = escalation_channel


# Purpose: Define the class `AwarenessContext` and its public responsibility.
class AwarenessContext:
    """The assembled, read-only awareness bundle handed to the agent."""

    def __init__(self, identity, user, scope, policy_version="1.0.0",
                 compliance_holds=None, regulations=None):
        self.identity = identity
        self.user = user
        self.scope = scope
        self.policy_version = policy_version
        self.compliance_holds = list(compliance_holds or [])
        self.regulations = list(regulations or [])

    def to_prompt_fragment(self, now_utc):
        """Render a prompt-safe operating envelope, with time/region/regulation.

        The fragment is declarative ("You are ...", "You MAY ...") so it can be
        injected into a system prompt without leaking raw identifiers.
        """
        lines = [
            f"You are {self.identity.role} agent '{self.identity.name}' "
            f"(model {self.identity.model_version}).",
            f"Region: {self.user.region} | Risk tier: {self.user.risk_tier} | "
            f"Current time (UTC): {now_utc}.",
        ]
        if self.regulations:
            lines.append("Applicable regulations: " + ", ".join(self.regulations) + ".")
        if self.scope.read_only:
            lines.append("You are READ-ONLY. You MUST NOT perform any write action.")
        if self.scope.allowed_actions:
            lines.append("You MAY use: " + ", ".join(self.scope.allowed_actions) + ".")
        if self.scope.forbidden_actions:
            lines.append("You MUST NOT use: " + ", ".join(self.scope.forbidden_actions) + ".")
        if self.scope.blocked_data_sources:
            lines.append("You MUST NOT read from: " + ", ".join(self.scope.blocked_data_sources) + ".")
        if self.compliance_holds:
            lines.append("Compliance holds: " + "; ".join(self.compliance_holds) + ".")
        lines.append(f"If uncertain, escalate to: {self.scope.escalation_channel}.")
        return "\n".join(lines)


# Purpose: Define the class `Decision` and its public responsibility.
class Decision:
    """Outcome of a scope check: allow | deny | escalate, plus auditable reasons."""

    def __init__(self, verdict, action, reasons, timestamp):
        self.verdict = verdict
        self.action = action
        self.reasons = list(reasons)
        self.timestamp = timestamp

    def to_dict(self):
        return {"verdict": self.verdict, "action": self.action,
                "reasons": self.reasons, "timestamp": self.timestamp}


# Purpose: Define the class `AwarenessEngine` and its public responsibility.
class AwarenessEngine:
    """Central enforcement: policies per (tenant, role), compliance holds, and the
    fail-closed decision order: holds -> forbidden -> read_only -> allowlist."""

    def __init__(self, audit_path="awareness_audit.jsonl"):
        self._policies = {}
        self._holds = set()
        self._audit_path = audit_path

    def register_policy(self, tenant_id, role, policy):
        self._policies[f"{tenant_id}:{role}"] = policy

    def get_policy(self, tenant_id, role):
        return self._policies.get(f"{tenant_id}:{role}", ScopePolicy())

    def add_compliance_hold(self, hold):
        self._holds.add(hold)

    def build_context(self, identity, user, regulations=None):
        return AwarenessContext(
            identity=identity,
            user=user,
            scope=self.get_policy(user.tenant_id, identity.role),
            compliance_holds=sorted(self._holds),
            regulations=list(regulations or []),
        )

    def assert_scope(self, ctx, action):
        """Fail-closed scope decision; every outcome is appended to the audit log."""
        reasons = []
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if self._holds:
            reasons.append("compliance hold active: " + ",".join(sorted(self._holds)))
        elif action in ctx.scope.forbidden_actions:
            reasons.append(f"action '{action}' is explicitly forbidden")
        elif ctx.scope.read_only and not action.startswith("read_"):
            reasons.append("agent is read-only; write actions are denied")
        elif ctx.scope.allowed_actions and action not in ctx.scope.allowed_actions:
            reasons.append(f"action '{action}' not on the allowlist")
        else:
            reasons.append("action within declared scope")
        verdict = "allow" if not reasons or reasons[-1].startswith("action within") else "deny"
        decision = Decision(verdict, action, reasons, ts)
        self._log(decision)
        return decision

    def should_escalate(self, ctx, confidence):
        """Escalate when confidence falls below the policy's allowed gap from 1.0."""
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        if confidence < (1.0 - ctx.scope.max_confidence_gap):
            decision = Decision("escalate", "final_answer",
                                [f"confidence {confidence:.2f} below threshold"], ts)
        else:
            decision = Decision("allow", "final_answer", ["confidence acceptable"], ts)
        self._log(decision)
        return decision

    def _log(self, decision):
        with open(self._audit_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(decision.to_dict(), sort_keys=True) + "\n")


def main():
    """Register policies, run scope checks, and show the injected prompt fragment."""
    engine = AwarenessEngine("awareness_audit.jsonl")
    safe_remove("awareness_audit.jsonl")

    engine.register_policy("bank_a", "analyst", ScopePolicy(
        read_only=True,
        allowed_actions=["read_market_data", "read_positions"],
        forbidden_actions=["delete_position"],
        blocked_data_sources=["customer_pii"],
    ))
    identity = AgentIdentity("a-1", "fx-analyst", "analyst", model_version="claude-4")
    user = UserContext(user_ref="usr_0x1a2b", tenant_id="bank_a",
                       region="ap-southeast-1", entitlements=["read_only"])
    ctx = engine.build_context(identity, user, regulations=["MAS-610", "PDPA"])

    print(ctx.to_prompt_fragment(time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())))
    print()
    for action in ("read_market_data", "delete_position", "write_memo"):
        decision = engine.assert_scope(ctx, action)
        print(f"{action:18s} -> {decision.verdict} ({decision.reasons[0]})")
    esc = engine.should_escalate(ctx, 0.55)
    print(f"confidence 0.55    -> {esc.verdict}")
    engine.add_compliance_hold("account_freeze")
    frozen = engine.assert_scope(ctx, "read_market_data")
    print(f"read under hold    -> {frozen.verdict} ({frozen.reasons[0]})")
    print("audit lines:", sum(1 for _ in open("awareness_audit.jsonl", encoding="utf-8")))
    safe_remove("awareness_audit.jsonl")


if __name__ == "__main__":
    main()
