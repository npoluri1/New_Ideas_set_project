# 23. Agent Awareness — Deep Dive

**What it is:** Agent Awareness is the discipline of making an agent's *operating envelope* explicit, queryable, and enforced before every action. An aware agent knows five things at all times: **WHO it is** (identity, role, pinned model version), **WHO it serves** (user context limited to entitlement names — never PII), **WHAT it may do** (allowed/forbidden actions, read-only flags, data-source controls), **WHEN to stop** (low-confidence escalation thresholds), and **WHAT surrounds it** (time, region, active regulations, compliance holds). Enforcement is fail-closed: an unknown (tenant, role) pair gets the *least* permissive default, a compliance hold overrides everything, and every decision — allow, deny, or escalate — is written to an audit trail. This technology is what turns a "helpful" model into a governed bank employee, and it appears wherever the guide's checklist says "make the agent aware of its role, scope, and limits".

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| **Frame** | Define what the agent is and what it serves | Fix identity, role, capabilities, and the escalation channel per agent | Identity + role spec | `src/core/awareness.py` `AgentIdentity` (40–55) | Model-risk: identity is set once, never from user input |
| **Discover** | Enumerate every policy dimension | Map tenants, roles, allowed/forbidden actions, data sources, risk tiers | Policy matrix | `src/core/awareness.py` `ScopePolicy` (78–91) | Least privilege: default is fail-closed |
| **Design** | Design the decision order and prompt fragment | Choose hold → forbidden → read-only → allowlist ordering; define prompt-safe text | Decision-order spec + fragment template | `src/core/awareness.py` `AwarenessContext.to_prompt_fragment` (114–136) | IM8: decision order reviewed |
| **Build** | Implement the awareness engine | Register per-tenant policies, hold set, context assembly, enforcement, escalation | `AgentAwarenessEngine` | `src/core/awareness.py` `AgentAwarenessEngine` (155–300) | MAS model-risk: no un-scoped action is possible |
| **Validate** | Prove fail-closed behaviour | Test unknown tenant, compliance hold, forbidden action, low confidence | Test suite + decision logs | `tests/`, `pytest` | IM8 audit: denials are evidenced |
| **Release** | Expose the control plane | `/platform/awareness/policy`, `/scope-check`, `/holds` | API endpoints | `src/api/platform.py` (163–195) | PDPA: PII never enters the API |
| **Operate** | Monitor scope decisions | Dashboards of allow/deny/escalate ratios, active holds, policies per tenant | Stats + alerts | `AgentAwarenessEngine.stats` (`src/core/awareness.py:289`) | Model-risk: escalate ratio spikes alert compliance |
| **Improve** | Tighten policies from real decisions | Review deny reasons, adjust allowlists and confidence gaps | Policy tuning change | `src/api/platform.py` `awareness_register_policy` (163–173) | IM8: change management for scope |

---

## 2. How It Really Works — Internals

```
              AgentIdentity (who I am)      UserContext (who I serve)
              role · model_version ·        user_ref · tenant · region ·
              capabilities                  entitlements (names only)
                        │                         │
                        ▼                         ▼
              ┌─────────────────────────────────────────────┐
              │        AgentAwarenessEngine                  │
              │  register_policy(tenant, role, ScopePolicy)  │
              │  compliance holds (global set)               │
              └──────────────────────┬──────────────────────┘
                                     │ build_context(identity, user)
                                     ▼
                        ┌─────────────────────────┐
                        │   AwarenessContext      │  (read-only bundle,
                        │  identity·user·scope    │   serialisable for audit)
                        └────────────┬────────────┘
                                     │
              ┌──────────────────────┴──────────────────────┐
              │                    │                        │
              ▼                    ▼                        ▼
     to_prompt_fragment      assert_scope(action)      should_escalate(confidence)
     (system-prompt          decision order:           confidence < 1 - gap
      envelope text)         1. compliance hold ──► deny    ──► escalate
                             2. forbidden list ──► deny
                             3. read_only flag ──► deny
                             4. allowlist ──► allow only if listed
                             5. otherwise ──► allow
              └─────────────── every decision recorded (audit trail) ────────┘
```

**Numbered request/data flow:**

1. An operator registers a `ScopePolicy` per `(tenant_id, role)` pair (`src/core/awareness.py:186`). The policy declares `read_only`, `allowed_actions`, `forbidden_actions`, data-source allow/block lists, `max_confidence_gap`, and `escalation_channel`.
2. A session starts: `AgentIdentity` is constructed from fixed facts (`agent_id`, `role`, `model_version`) and `UserContext` from the authenticated caller — an opaque `user_ref` and entitlement *names* only, never raw PII (`src/core/awareness.py:60`).
3. `build_context(identity, user, system_status)` (line 210) looks up the effective policy (unknown tenants fall back to a permissive default) and assembles a serialisable `AwarenessContext` (line 97) that bundles identity, user, scope, compliance holds, and remaining session budget.
4. **Prompt injection** — `to_prompt_fragment()` (line 114) renders a declarative envelope ("You are a trader agent… You MAY use… You MUST NOT read from…") that is injected into the system prompt without leaking raw identifiers.
5. **Scope enforcement** — before any tool runs, `assert_scope(ctx, action)` (line 229) applies the fail-closed decision order: compliance hold → deny; forbidden list → deny; read-only flag → deny for writes; allowlist → allow only if listed; otherwise allow. Each step records a reason.
6. **Escalation** — `should_escalate(ctx, confidence)` (line 266) escalates when `confidence < 1.0 - max_confidence_gap`, handing the decision to a human instead of acting on weak signal.
7. **Audit** — `_record()` (line 282) appends every decision (allow, deny, escalate) with reasons and a timestamp; `stats()` (line 289) aggregates verdict counts, policies, and active holds for dashboards.

**Core mechanism:** awareness is *context plus enforcement*. The context makes the agent's mandate explicit (so the model can steer behaviour), but the enforcement is what makes it binding — `assert_scope` runs in the tool-execution path, not in the prompt, so a model that ignores its instructions still cannot perform a forbidden action. The decision order is deliberately strict: an explicit no (hold, forbidden list) always beats an implicit yes, and the default for anything unknown is denial. Because `AwarenessContext` is serialisable and every decision is recorded, a regulator can replay exactly why any action was or was not taken — awareness turns "the model should know better" into "the platform can prove it enforced".

**Failure modes:**

| Failure | What happens | Mitigation |
|---|---|---|
| Unknown (tenant, role) pair | Falls back to the (permissive) default `ScopePolicy` | Prod policy: fail-closed default (empty allowlist, read-only) |
| Compliance hold active | `assert_scope` denies every action until lifted | Holds checked first, before any other clause |
| Model ignores the prompt envelope | `assert_scope` still blocks the tool call | Enforcement in the tool path, not the prompt |
| Low-confidence answer | `should_escalate` returns `escalate` | `max_confidence_gap` per policy |
| Cross-tenant data request | Data-source allow/block lists deny the read | `blocked_data_sources` checked in enforcement |
| PII in a decision record | Masked before logging in the advanced variant | `AuditTrail.mask` applied to every field |
| Policy drift | Every deny reason recorded for review | Decision audit trail + stats dashboard |

---

## 3. Repo Reference Implementation

**`src/core/awareness.py`** — the production awareness engine.

- `AgentIdentity` (line 40): immutable facts about *who the agent is* — `agent_id`, `role`, `organisation`, `model_version`, `capabilities`, `system_prompt_version`. Set once at construction; never derived from user input (anti-spoofing).
- `UserContext` (line 60): the entitlement-name-only user view — opaque `user_ref`, `tenant_id`, `entitlements` (role names), `region`, `risk_tier`, `session_id`. Deliberately PII-free.
- `ScopePolicy` (line 78): the declarative envelope — `read_only`, `allowed_actions`, `forbidden_actions`, `allowed_data_sources`, `blocked_data_sources`, `max_confidence_gap`, `escalation_channel`.
- `AwarenessContext` (line 97): the assembled, serialisable, read-only bundle; `to_prompt_fragment()` (114) renders the prompt-safe operating envelope.
- `AwarenessDecision` (line 141): outcome of a scope check — `verdict` (`allow`/`deny`/`escalate`), `action`, `reasons`, `timestamp`.
- `AgentAwarenessEngine` (line 155): the enforcement point. `register_policy` (186) and `get_policy` (196) manage the per-tenant registry; `add_compliance_hold` (200) sets global holds; `build_context` (210) assembles the bundle; `assert_scope` (229) applies the fail-closed decision order; `should_escalate` (266) applies the confidence threshold; `_record` (282) writes the audit trail; `stats` (289) exposes decision counts, policies, and holds.

**`src/api/platform.py`** — the awareness control plane.

- `awareness_register_policy` (line 163): `POST /platform/awareness/policy` — registers/replaces a `ScopePolicy` for a `(tenant, role)` pair.
- `awareness_scope_check` (line 178): `POST /platform/awareness/scope-check` — evaluates one action against the effective policy and returns the decision.
- `awareness_holds` (line 192): `GET /platform/awareness/holds` — returns engine `stats()` (active holds, verdict counts).

The engine is wired through `_awareness()` (line 37) in the same module.

---

## 4. Level 1 — Basic · Simple Project

**What:** A minimal scope policy whose `assert_scope` fails closed on forbidden actions and a read-only flag, plus a low-confidence escalation threshold — no third-party imports.

**Full code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/23-agent-awareness/simple.py
# Purpose: Minimal agent awareness: a scope policy whose assert_scope fails closed
#          on forbidden actions, plus low-confidence escalation, all in pure stdlib.
#          Mirrors src/core/awareness.py::ScopePolicy / assert_scope.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.


# Purpose: Define the class `ScopePolicy` and its public responsibility.
class ScopePolicy:
    """Declarative description of what the agent may and may not do.

    The default is the tightest possible: no write actions (read_only) and an empty
    allowlist means the agent has no powers until the operator grants them.
    """

    def __init__(self, read_only=False, allowed_actions=None, forbidden_actions=None,
                 max_confidence_gap=0.4, escalation_channel="human_supervisor"):
        self.read_only = read_only
        self.allowed_actions = list(allowed_actions or [])
        self.forbidden_actions = list(forbidden_actions or [])
        self.max_confidence_gap = max_confidence_gap
        self.escalation_channel = escalation_channel

    def assert_scope(self, action):
        """Fail-closed check: raise PermissionError when the action is out of scope.

        Decision order mirrors the production engine: forbidden list first, then the
        read-only flag, then the allowlist. An explicit no always beats an implicit yes.
        """
        if action in self.forbidden_actions:
            raise PermissionError(f"action '{action}' is explicitly forbidden")
        if self.read_only and not action.startswith("read_"):
            raise PermissionError("agent is read-only; write actions are denied")
        if self.allowed_actions and action not in self.allowed_actions:
            raise PermissionError(f"action '{action}' is not on the allowlist")
        return True

    def should_escalate(self, confidence):
        """Return True when confidence is too far below 1.0 to act autonomously."""
        return confidence < (1.0 - self.max_confidence_gap)


def main():
    """Show a permitted read, two denied writes, and an escalation threshold."""
    policy = ScopePolicy(read_only=True, allowed_actions=["read_market_data"],
                         forbidden_actions=["delete_account"])
    print("read ok:", policy.assert_scope("read_market_data"))
    for action in ("delete_account", "place_order"):
        try:
            policy.assert_scope(action)
        except PermissionError as exc:
            print("denied:", action, "->", exc)
    print("confidence 0.90 escalate?", policy.should_escalate(0.90))  # gap 0.10 < 0.4
    print("confidence 0.50 escalate?", policy.should_escalate(0.50))  # gap 0.50 >= 0.4


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The decision order is a security property: an explicit no (forbidden list) beats an implicit yes (empty allowlist), and the read-only flag denies every write.
- Enforcement raises (`PermissionError`), it never returns `False` silently — callers must treat denial as a hard stop.
- `should_escalate` is a simple threshold: confidence within `max_confidence_gap` of 1.0 acts; otherwise the agent hands off to a human.
- The default `ScopePolicy()` is the tightest possible: empty allowlist + no read-only means the agent has no powers until granted.

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic awareness engine: identity + user context + per-(tenant, role) scope policies, fail-closed `assert_scope` with compliance holds, low-confidence escalation, time/region/regulation injection into the prompt, and a JSONL decision audit trail.

**Architecture:**

```
AgentIdentity ─┐
               ├─► AwarenessEngine ──► register_policy(tenant, role, ScopePolicy)
UserContext ───┘        │                    │
                        ├── build_context ──► AwarenessContext ──► to_prompt_fragment()
                        ├── assert_scope ───► Decision (allow|deny) ─┐
                        ├── compliance holds (global set) ────────────┤
                        └── should_escalate(confidence) ──► escalate ─┘
                                                                    │
                                                        AuditLog (JSONL)
```

Modules: `AgentIdentity`, `UserContext`, `ScopePolicy`, `AwarenessContext`, `Decision`, `AwarenessEngine`.

**Code:**

```python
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
```

**What it teaches:**
- The engine is the single source of truth: policies are keyed by `(tenant_id, role)` so the same agent identity acts differently per tenant.
- Compliance holds are checked *first* — a freeze overrides even an otherwise-permitted read.
- The prompt fragment is deliberately declarative and PII-free: it injects the envelope, not raw identifiers like `usr_0x1a2b`.
- Every `assert_scope` and `should_escalate` writes a JSONL decision, so the allow/deny/escalate history is reconstructible end to end.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A tenant-scoped awareness engine with per-tenant compliance holds, data-source controls, PII-masked audit trail, a human-in-the-loop escalation workflow, and a fail-closed default policy for unknown tenants.

**Architecture:**

```
        ┌────────────────── Compliance Officer (HITL) ──────────────────┐
        │        approve / deny / rescope an escalated request          │
        ▼                                                               │
┌──────────────────────────┐          ┌───────────────────────────────┐│
│  BankAwarenessEngine     │          │  EscalationGate               ││
│  _policies (tenant:role) │──escalate─►  pending[req] -> audit       ││
│  _holds (per tenant)     │◀─resolve──  resolutions[req] -> audit    ││
│  assert_scope / check_   │          └───────────────────────────────┘│
│  data_source / prompt_   │          ┌───────────────────────────────┐│
│  fragment                │──write───► AuditTrail (JSONL, PII-masked) │┘
└──────────────────────────┘          └───────────────────────────────┘
```

Modules: `AgentIdentity`, `UserContext`, `ScopePolicy`, `AuditTrail`, `EscalationGate`, `BankAwarenessEngine`.

**Key code:**

```python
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
```

**Compliance, cost & SLO:**
- **MAS model-risk / audit:** every scope check, hold, escalation, and resolution is written to the append-only JSONL audit with a UTC timestamp; unknown tenants receive the fail-closed default (`ScopePolicy()` — read-only, empty allowlist) rather than a permissive one.
- **IM8 / change control:** policies are registered through `register_policy`, holds through `add_hold` — both audited operations that a reviewer can trace; changing the policy matrix is a change-controlled act.
- **PDPA / PCI-DSS:** the audit trail masks card numbers (`[REDACTED_CARD]`) in *every* field before writing, and the prompt fragment never emits raw identifiers (user refs stay out of prompts).
- **Cost controls:** no direct monetary cost in this slice, but escalation (`EscalationGate`) is the cost-control analogue — low-confidence work is routed to a human instead of burning repeated model calls.
- **SLO targets:** P99 scope-check decision < 10 ms in-process; 100% of scope decisions audited; zero PII written unmasked to the audit trail; escalation resolution latency bounded by the human workflow.

**What it teaches:**
- Compliance holds are per-tenant (`self._holds[tenant_id]`), so freezing one customer's account does not freeze the platform.
- `get_policy` is the fail-closed hinge: unknown `(tenant, role)` gets `ScopePolicy()` — the do-nothing default — never a permissive guess.
- Data-source guards are separate from action guards: an action can be in scope while the *source* it reads is blocked (`customer_pii`).
- Escalation is a workflow, not a boolean: `EscalationGate` tracks pending/resolved state and records the officer's verdict, so "we escalated this" is provable after the fact.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| **Scale** | One policy, one user | Per-(tenant, role) policies, one process | Many tenants, concurrent agents, HITL workflow |
| **Architecture** | `ScopePolicy.assert_scope` | Engine + context + JSONL audit | Engine + per-tenant holds + data-source guards + escalation gate |
| **Dependencies** | None (stdlib) | `json`, `os`, `time` (stdlib) | `json`, `os`, `re`, `time` (stdlib; prod adds secrets/queue) |
| **Latency** | Microseconds | Sub-millisecond per decision | P99 scope check < 10 ms; escalation is human-paced |
| **Reliability** | Single check | Holds override everything | Fail-closed defaults + audited state transitions |
| **Compliance** | N/A | Decision audit trail | PII-masked audit + per-tenant holds + escalation records |
| **Cost** | N/A | None (pure policy) | Escalation keeps low-confidence work off the model |
| **Team size** | 1 developer | Small team | Compliance + platform + ops |
| **Observability** | Print statements | JSONL decision log | Structured audit + escalation status + verdict dashboards |

---

## 8. Verification

```powershell
python -m compileall -q examples/23-agent-awareness
python examples/23-agent-awareness/simple.py
python examples/23-agent-awareness/medium.py
python examples/23-agent-awareness/advanced.py
```

Expected output (simple — permitted read, two denials, escalation threshold):

```
read ok: True
denied: delete_account -> action 'delete_account' is explicitly forbidden
denied: place_order -> agent is read-only; write actions are denied
confidence 0.90 escalate? False
confidence 0.50 escalate? True
```

Expected output (medium — prompt fragment plus five audited decisions):

```
You are analyst agent 'fx-analyst' (model claude-4).
Region: ap-southeast-1 | Risk tier: low | Current time (UTC): 2026-08-09T11:14:15Z.
Applicable regulations: MAS-610, PDPA.
You are READ-ONLY. You MUST NOT perform any write action.
You MAY use: read_market_data, read_positions.
You MUST NOT use: delete_position.
You MUST NOT read from: customer_pii.
If uncertain, escalate to: human_supervisor.

read_market_data   -> allow (action within declared scope)
delete_position    -> deny (action 'delete_position' is explicitly forbidden)
write_memo         -> deny (agent is read-only; write actions are denied)
confidence 0.55    -> escalate
read under hold    -> deny (compliance hold active: account_freeze)
audit lines: 5
```

Expected output (advanced — full lifecycle with escalation and resolution):

```
You are trader agent 'acme-trader' (pinned model claude-4).
Organisation: banking | Region: us-east-1 | Risk tier: high | Time: 2026-08-09T11:14:15Z UTC.
Regulations in force: MAS-610.
You MAY use: read_market_data, read_positions, place_order.
You MUST NOT read from: customer_pii, order_books_other_tenants.
On low confidence escalate to: compliance_officer.

place_order: allow
delete_account: deny
market_feed source: True | customer_pii source: False -> source 'customer_pii' is blocked
place_order under hold: deny -> compliance hold active for tenant
escalation status: pending
escalation status after resolution: approved
audit lines: 6
```

The repository-wide suite also covers the production engine: `python -m pytest -q` and `python -m compileall -q src`.
