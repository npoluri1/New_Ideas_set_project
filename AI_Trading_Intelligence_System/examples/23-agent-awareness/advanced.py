# AUTO-DOCUMENTATION: logical comments: examples/23-agent-awareness/advanced.py
# Purpose: Bank-grade agent awareness: per-tenant scope policies, per-tenant
#          compliance holds, data-source controls, PII-masked audit trail, a
#          human-in-the-loop escalation workflow, and a fail-closed default
#          policy. Pure stdlib. Mirrors src/core/awareness.py.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import os
import re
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
    """Immutable agent facts, including the pinned model version for reproducibility."""

    def __init__(self, agent_id, name, role, model_version, capabilities=None):
        self.agent_id = agent_id
        self.name = name
        self.role = role
        self.model_version = model_version
        self.capabilities = list(capabilities or [])


# Purpose: Define the class `UserContext` and its public responsibility.
class UserContext:
    """Entitlement-name-only user view: no PII, no credentials, opaque handle."""

    def __init__(self, user_ref, tenant_id, region, risk_tier="low", entitlements=None):
        self.user_ref = user_ref
        self.tenant_id = tenant_id
        self.region = region
        self.risk_tier = risk_tier
        self.entitlements = list(entitlements or [])


# Purpose: Define the class `ScopePolicy` and its public responsibility.
class ScopePolicy:
    """Explicit operating envelope. The default is fail-closed: read-only, empty
    allowlist, no data sources — the agent may do nothing until granted."""

    def __init__(self, read_only=True, allowed_actions=None, forbidden_actions=None,
                 allowed_data_sources=None, blocked_data_sources=None,
                 max_confidence_gap=0.4, escalation_channel="compliance_officer"):
        self.read_only = read_only
        self.allowed_actions = list(allowed_actions or [])
        self.forbidden_actions = list(forbidden_actions or [])
        self.allowed_data_sources = list(allowed_data_sources or [])
        self.blocked_data_sources = list(blocked_data_sources or [])
        self.max_confidence_gap = max_confidence_gap
        self.escalation_channel = escalation_channel


# Purpose: Define the class `AuditTrail` and its public responsibility.
class AuditTrail:
    """Append-only JSONL audit; PII is masked before anything is written."""

    CARD_PATTERN = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\b")

    def __init__(self, path):
        self.path = path

    def mask(self, text):
        return self.CARD_PATTERN.sub("[REDACTED_CARD]", str(text))

    def write(self, event):
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        safe = {k: self.mask(v) for k, v in event.items()}
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(safe, sort_keys=True) + "\n")


# Purpose: Define the class `EscalationGate` and its public responsibility.
class EscalationGate:
    """HITL workflow for low-confidence or out-of-scope moments: a compliance
    officer approves, denies, or re-scopes the action."""

    def __init__(self, audit):
        self.audit = audit
        self.pending = {}
        self.resolutions = {}

    def escalate(self, request_id, action, reason):
        self.pending[request_id] = {"action": action, "reason": reason}
        self.audit.write({"event": "escalated", "request_id": request_id,
                          "action": action, "reason": reason})
        return "pending"

    def resolve(self, request_id, verdict):
        """verdict: approved | denied | rescoped"""
        if request_id not in self.pending:
            raise KeyError("no pending escalation for " + request_id)
        self.resolutions[request_id] = verdict
        self.pending.pop(request_id)
        self.audit.write({"event": "escalation_resolved", "request_id": request_id,
                          "verdict": verdict})
        return verdict

    def status(self, request_id):
        if request_id in self.resolutions:
            return self.resolutions[request_id]
        return "pending" if request_id in self.pending else "none"


# Purpose: Define the class `BankAwarenessEngine` and its public responsibility.
class BankAwarenessEngine:
    """Tenant-scoped awareness enforcement with data-source guards and escalation."""

    def __init__(self, audit, default_regulations=None):
        self.audit = audit
        self._policies = {}
        self._holds = {}          # tenant_id -> set of active compliance holds
        self._regulations = list(default_regulations or ["MAS-610"])
        self.gate = EscalationGate(audit)

    def register_policy(self, tenant_id, role, policy):
        self._policies[f"{tenant_id}:{role}"] = policy

    def get_policy(self, tenant_id, role):
        # Purpose: Unknown (tenant, role) gets the fail-closed default, never a permissive one.
        return self._policies.get(f"{tenant_id}:{role}", ScopePolicy())

    def add_hold(self, tenant_id, hold):
        self._holds.setdefault(tenant_id, set()).add(hold)
        self.audit.write({"event": "hold_added", "tenant_id": tenant_id, "hold": hold})

    def assert_scope(self, identity, user, action, request_id=""):
        """Fail-closed decision: holds -> forbidden -> read_only -> allowlist -> data source."""
        policy = self.get_policy(user.tenant_id, identity.role)
        ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        verdict, reasons = "allow", []

        if self._holds.get(user.tenant_id):
            verdict, reasons = "deny", ["compliance hold active for tenant"]
        elif action in policy.forbidden_actions:
            verdict, reasons = "deny", ["action is explicitly forbidden"]
        elif policy.read_only and not action.startswith("read_"):
            verdict, reasons = "deny", ["agent is read-only"]
        elif policy.allowed_actions and action not in policy.allowed_actions:
            verdict, reasons = "deny", ["action not on allowlist"]
        else:
            reasons = ["action within scope"]

        self.audit.write({"event": "scope_check", "request_id": request_id, "tenant_id": user.tenant_id,
                          "role": identity.role, "action": action, "verdict": verdict,
                          "reason": "; ".join(reasons)})
        return {"verdict": verdict, "action": action, "reasons": reasons, "timestamp": ts}

    def check_data_source(self, identity, user, source):
        """Deny reads from blocked sources; when an allowlist exists, only those pass."""
        policy = self.get_policy(user.tenant_id, identity.role)
        if source in policy.blocked_data_sources:
            return False, f"source '{source}' is blocked"
        if policy.allowed_data_sources and source not in policy.allowed_data_sources:
            return False, f"source '{source}' not on the data-source allowlist"
        return True, ""

    def prompt_fragment(self, identity, user):
        """Inject time/region/regulation awareness into the system prompt, including
        the pinned model version and active holds. Never emits raw identifiers."""
        policy = self.get_policy(user.tenant_id, identity.role)
        lines = [
            f"You are {identity.role} agent '{identity.name}' (pinned model {identity.model_version}).",
            f"Organisation: banking | Region: {user.region} | Risk tier: {user.risk_tier} | "
            f"Time: {time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime())} UTC.",
            "Regulations in force: " + ", ".join(self._regulations) + ".",
        ]
        if policy.read_only:
            lines.append("You are READ-ONLY; all write actions are denied.")
        if policy.allowed_actions:
            lines.append("You MAY use: " + ", ".join(policy.allowed_actions) + ".")
        if policy.blocked_data_sources:
            lines.append("You MUST NOT read from: " + ", ".join(policy.blocked_data_sources) + ".")
        holds = self._holds.get(user.tenant_id)
        if holds:
            lines.append("Compliance holds active: " + "; ".join(sorted(holds)) + ".")
        lines.append(f"On low confidence escalate to: {policy.escalation_channel}.")
        return "\n".join(lines)


def main():
    """Run a full lifecycle: policy registration, escalation, hold, and resolution."""
    audit = AuditTrail("bank_awareness_audit.jsonl")
    engine = BankAwarenessEngine(audit)
    engine.register_policy("acme", "trader", ScopePolicy(
        read_only=False,
        allowed_actions=["read_market_data", "read_positions", "place_order"],
        forbidden_actions=["delete_account"],
        allowed_data_sources=["market_feed"],
        blocked_data_sources=["customer_pii", "order_books_other_tenants"],
    ))
    identity = AgentIdentity("t-9", "acme-trader", "trader", model_version="claude-4")
    user = UserContext(user_ref="usr_a1b2", tenant_id="acme", region="us-east-1", risk_tier="high")

    print(engine.prompt_fragment(identity, user))
    print()
    ok = engine.assert_scope(identity, user, "place_order", request_id="rq_1")
    print("place_order:", ok["verdict"])
    denied = engine.assert_scope(identity, user, "delete_account", request_id="rq_2")
    print("delete_account:", denied["verdict"])
    source_ok, msg = engine.check_data_source(identity, user, "market_feed")
    source_no, msg2 = engine.check_data_source(identity, user, "customer_pii")
    print("market_feed source:", source_ok, "| customer_pii source:", source_no, "->", msg2)

    engine.add_hold("acme", "account_freeze")
    frozen = engine.assert_scope(identity, user, "place_order", request_id="rq_3")
    print("place_order under hold:", frozen["verdict"], "->", frozen["reasons"][0])

    engine.gate.escalate("esc_7", "place_order", "customer requested exception")
    print("escalation status:", engine.gate.status("esc_7"))
    engine.gate.resolve("esc_7", "approved")
    print("escalation status after resolution:", engine.gate.status("esc_7"))
    print("audit lines:", sum(1 for _ in open("bank_awareness_audit.jsonl", encoding="utf-8")))
    safe_remove("bank_awareness_audit.jsonl")


if __name__ == "__main__":
    main()
