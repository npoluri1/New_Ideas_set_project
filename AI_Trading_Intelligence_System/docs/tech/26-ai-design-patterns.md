# 26. AI Design Patterns — Deep Dive

**What it is:** AI Design Patterns is the governance layer that turns a free-for-all of prompt tricks into an *approved, catalogued, audited* set of reusable solution shapes. The catalogue documents each pattern's category (retrieval, reasoning, orchestration, safety, resilience), when to use it, its risks, and the repo code that implements it — so a team choosing a pattern for a task can compare documented trade-offs instead of improvising. The runtime registry is the enforcement half: only allowlisted patterns can be *activated*, unknown patterns raise `ValueError`, high-risk patterns (like human-in-the-loop) require an explicit oversight approval, and every activation is written to an architecture-decision audit log. This technology appears wherever the guide's checklist says "choose the pattern based on the task" and "keep a single source of truth for approved patterns".

---

## 1. End-to-End Lifecycle

| Phase | Goal | Key activities | Outputs / artifacts | Repo mapping | Gate / control |
|---|---|---|---|---|---|
| **Frame** | Decide that pattern governance is needed | Agree on the catalogued pattern set, categories, and who approves new patterns | Pattern taxonomy + approval authority | `prompts/enterprise-implementation-guide.md` §26 | Model-risk: patterns are reviewed before use |
| **Discover** | Enumerate every pattern with its trade-offs | Document `when_to_use`, `risks`, `implementation_refs`, human-oversight flag per pattern | `PATTERN_CATALOG` | `src/core/patterns.py` `PATTERN_CATALOG` (65–211) | Architecture board: catalog is the single source of truth |
| **Design** | Design the registry and its enforcement | Choose allowlist semantics, activation record schema, failure policy (loud) | Registry spec | `src/core/patterns.py` `PatternRegistry` (216–267) | IM8: registry changes are change-controlled |
| **Build** | Implement catalog + registry | Wire `is_approved`, `activate` with loud denial, `stats` | `PatternRegistry` | `src/core/patterns.py` (216–267) | MAS model-risk: unapproved patterns cannot activate |
| **Validate** | Prove governance holds | Test unknown-pattern denial, oversight enforcement, audit completeness | Test suite + activation log | `tests/`, `pytest` | IM8 audit: every activation evidenced |
| **Release** | Expose the pattern control plane | `/platform/patterns/catalog`, `/platform/patterns/activate` | API endpoints | `src/api/platform.py` (269–285) | PCI-DSS: activation denials are 400s |
| **Operate** | Monitor pattern usage | Dashboards of activations per pattern/category, denied attempts | Stats + alerts | `PatternRegistry.stats` (`src/core/patterns.py:258`) | Model-risk: shadow patterns surface as denials |
| **Improve** | Evolve the catalog from usage | Add/remove patterns with audited allowlist changes | Catalog change | `PatternRegistry` + docs | IM8: change management for the catalog |

---

## 2. How It Really Works — Internals

```
                    ┌─────────────────────────────────────────────┐
                    │        PATTERN_CATALOG (18 patterns)        │
                    │  rag · react · chain_of_thought · tree_of_  │
                    │  thought · self_consistency · reflection ·  │
                    │  plan_execute · tool_use · human_in_the_    │
                    │  loop · multi_model · gateway_proxy ·       │
                    │  guardrails · retry_circuit_breaker ·       │
                    │  memory · checkpointing · compensation ·    │
                    │  graceful_degradation · output_schema       │
                    └──────────────────────┬──────────────────────┘
                                           │
                    ┌──────────────────────▼──────────────────────┐
                    │              PatternRegistry                │
                    │  _allowlist (default: whole catalog)        │
                    │  activate(pattern, context, outcome)        │
                    │    is_approved?  ──no──► raise ValueError   │
                    │    record PatternActivation ──► audit log   │
                    └──────────────────────┬──────────────────────┘
                                           │
                                           ▼
                    ┌─────────────────────────────────────────────┐
                    │  Implementation modules (pattern -> code)    │
                    │  rag → src/rag/pipeline.py                   │
                    │  react → src/core/react_engine.py            │
                    │  guardrails → src/core/guardrails/pipeline.py│
                    │  multi_model → src/llm/provider.py           │
                    │  ... (implementation_refs per pattern)       │
                    └─────────────────────────────────────────────┘
```

**Numbered request/data flow:**

1. An architecture team curates `PATTERN_CATALOG` (`src/core/patterns.py:65`) — 18 `PatternDefinition` records, each with `category`, `description`, `when_to_use`, `risks`, `implementation_refs`, and `requires_human_oversight`.
2. `PatternRegistry` is constructed with the allowlist; the default allowlist is the entire catalog (`src/core/patterns.py:223`), so nothing is approved that was not catalogued.
3. A developer calls `activate(pattern, context, outcome)` (line 240). `is_approved` (line 232) requires the pattern to be *both* in the allowlist *and* in the catalog.
4. **Loud failure** — an unapproved or unknown pattern raises `ValueError` (lines 246–247). The registry never silently ignores an activation attempt, so a pattern introduced by accident surfaces immediately.
5. **Record** — an approved activation is captured as a `PatternActivation` (line 55) with `pattern`, `context`, `outcome`, and a UTC `timestamp`, appended to `_activations` and logged (lines 248–256).
6. **Audit** — `stats()` (line 258) returns `approved_patterns`, `activations`, and per-pattern `activation_counts` for the governance dashboard.
7. **Expose** — the API layer (`src/api/platform.py`) serves the catalog and the activation endpoint to consumers; `activate` failures map to HTTP 400 (line 285).

**Core mechanism:** the registry is a *documented allowlist with loud denial*. The catalog is the decision aid — teams pick a pattern by reading `when_to_use` and `risks` instead of guessing. The registry is the enforcement — a pattern cannot be used at runtime unless it is catalogued and allowlisted, and every use is recorded. The two halves work together: the catalog makes the *choice* rational, the registry makes the *activation* auditable. Human oversight attaches where the risk is real: `human_in_the_loop` (and any pattern flagged `requires_human_oversight`) cannot be activated without a separate approval token, which is itself recorded in the audit log. This turns "design patterns" from a style guide into a control that a regulator can verify.

**Failure modes:**

| Failure | What happens | Mitigation |
|---|---|---|
| Developer uses an unvetted pattern | `activate` raises `ValueError`; nothing is recorded | `is_approved` requires allowlist + catalog membership |
| Pattern not in the catalog | `activate` raises `ValueError` | Catalog is the single source of truth |
| High-risk pattern activated casually | `PermissionError` unless an approval token is supplied | `requires_human_oversight` gate |
| Allowlist drift | `stats()` shows allowlist size and per-pattern counts | Dashboard + audited allowlist mutations |
| Activation history lost | `_activations` in memory; JSONL variant persists | Persisted audit file in medium/advanced variants |
| Shadow pattern usage | Denied attempts surface as errors / audit entries | Loud failure + architecture decision log |

---

## 3. Repo Reference Implementation

**`src/core/patterns.py`** — the production pattern governance module.

- `PatternDefinition` (line 42): metadata per pattern — `name`, `category`, `description`, `when_to_use`, `risks`, `implementation_refs`, `requires_human_oversight`.
- `PatternActivation` (line 55): the audited record of a pattern being used — `pattern`, `context`, `outcome`, `timestamp`.
- `PATTERN_CATALOG` (line 65): the curated, enterprise-approved set of **18** patterns across the categories: retrieval (`rag`), reasoning (`react`, `chain_of_thought`, `tree_of_thought`, `self_consistency`, `reflection`), orchestration (`plan_execute`, `tool_use`, `memory`), safety (`human_in_the_loop`, `gateway_proxy`, `guardrails`), resilience (`multi_model`, `retry_circuit_breaker`, `checkpointing`, `compensation`, `graceful_degradation`), and integration (`output_schema`). Each entry points at its implementation files via `implementation_refs`.
- `PatternRegistry` (line 216): the runtime gatekeeper. `is_approved` (232) = allowlist + catalog membership; `get` (236) returns pattern metadata; `activate` (240) fails loudly with `ValueError` for unapproved patterns and records a `PatternActivation`; `stats` (258) reports `approved_patterns`, `activations`, `activation_counts`.

**`src/api/platform.py`** — the pattern control plane.

- `patterns_catalog` (line 269): `GET /platform/patterns/catalog` — returns the full documented catalog with count.
- `patterns_activate` (line 278): `POST /platform/patterns/activate` — activates a pattern against the allowlist; `ValueError` becomes HTTP 400 (line 285).

The registry is wired through `_patterns()` (line 65) in the same module.

---

## 4. Level 1 — Basic · Simple Project

**What:** A minimal pattern registry: an approved catalog, an allowlist check, activation recording, and loud failure on unknown patterns — no third-party imports.

**Full code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/26-ai-design-patterns/simple.py
# Purpose: Minimal AI design-pattern registry: an approved catalog, an allowlist
#          check, activation recording, and loud failure on unknown patterns.
#          Mirrors src/core/patterns.py::PatternRegistry.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import time


# Purpose: Define the class `PatternDef` and its public responsibility.
class PatternDef:
    """Documented metadata for one approved design pattern."""

    def __init__(self, name, category, when_to_use, risks):
        self.name = name
        self.category = category
        self.when_to_use = when_to_use
        self.risks = risks

    def describe(self):
        return f"[{self.category}] {self.name}: {self.when_to_use} | risks: {self.risks}"


# Purpose: Define the class `PatternRegistry` and its public responsibility.
class PatternRegistry:
    """Runtime gatekeeper: only allowlisted patterns may be activated, and every
    activation is recorded for the architecture decision log."""

    def __init__(self, catalog):
        self._catalog = {p.name: p for p in catalog}
        self._allowlist = set(self._catalog)   # default: everything in the catalog
        self._activations = []

    def is_approved(self, pattern):
        return pattern in self._allowlist and pattern in self._catalog

    def activate(self, pattern, context=""):
        """Record a pattern activation; raise ValueError for unapproved patterns.

        Failing loudly (rather than silently ignoring) is what makes the registry a
        real control: a developer cannot introduce an unvetted pattern by accident.
        """
        if not self.is_approved(pattern):
            raise ValueError(f"pattern '{pattern}' is not on the enterprise allowlist")
        activation = {"pattern": pattern, "context": context,
                      "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self._activations.append(activation)
        return activation

    def stats(self):
        counts = {}
        for a in self._activations:
            counts[a["pattern"]] = counts.get(a["pattern"], 0) + 1
        return {"approved": sorted(self._allowlist),
                "activations": len(self._activations), "counts": counts}


def main():
    """Show approved activation, a denied pattern, and the audit stats."""
    catalog = [
        PatternDef("rag", "retrieval", "ground answers in owned documents", "context injection"),
        PatternDef("react", "reasoning", "multi-step tool-augmented reasoning", "runaway loops"),
        PatternDef("guardrails", "safety", "mandatory input/output controls", "over-blocking"),
    ]
    registry = PatternRegistry(catalog)
    print(registry.activate("rag", context="support chat").get("pattern"), "activated")
    try:
        registry.activate("autogen", context="anything")   # not in the catalog
    except ValueError as exc:
        print("denied:", exc)
    print("stats:", registry.stats())


if __name__ == "__main__":
    main()
```

**What it teaches:**
- `is_approved` requires *both* allowlist and catalog membership — a pattern cannot be allowed without being documented.
- Loud failure (`raise ValueError`) is the control: silent skipping would let an unvetted pattern slip through unnoticed.
- Every activation is a timestamped record, giving the architecture decision log its raw material.
- The default allowlist is the whole catalog, so the catalog itself is the approval mechanism.

---

## 5. Level 2 — Medium · Medium Project

**What:** A realistic pattern-governance slice: a documented catalog with keywords and repo references, a keyword-based recommender that suggests patterns for a task, an allowlist registry, and a persisted JSONL activation audit trail.

**Architecture:**

```
build_catalog() ──► Catalog ──► PatternRecommender (keyword scoring)
                         │             │
                         │             ▼
                         │       recommended pattern
                         ▼
                  PatternRegistry (allowlist gate)
                         │ is_approved → activate → JSONL audit file
                         ▼
                  pattern_audit.jsonl  ──► stats()
```

Modules: `PatternDef`, `Catalog`, `build_catalog`, `PatternRecommender`, `PatternRegistry`.

**Code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/26-ai-design-patterns/medium.py
# Purpose: Realistic AI design-pattern governance slice: a documented catalog, a
#          keyword-based pattern recommender, an allowlist registry, and a persisted
#          JSONL activation audit trail. Pure stdlib. Mirrors src/core/patterns.py.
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


# Purpose: Define the class `PatternDef` and its public responsibility.
class PatternDef:
    """One documented pattern: category, when_to_use, risks, human-oversight flag,
    and the repo code paths that implement it."""

    def __init__(self, name, category, when_to_use, risks, human_oversight=False,
                 keywords=None, implementation_refs=None):
        self.name = name
        self.category = category
        self.when_to_use = when_to_use
        self.risks = risks
        self.human_oversight = human_oversight
        self.keywords = list(keywords or [])
        self.implementation_refs = list(implementation_refs or [])

    def to_dict(self):
        return {"name": self.name, "category": self.category,
                "when_to_use": self.when_to_use, "risks": self.risks,
                "human_oversight": self.human_oversight,
                "implementation_refs": self.implementation_refs}


# Purpose: Define the class `Catalog` and its public responsibility.
class Catalog:
    """The enterprise-approved pattern set with decision guidance per pattern."""

    def __init__(self, patterns):
        self._patterns = {p.name: p for p in patterns}

    def all(self):
        return list(self._patterns.values())

    def get(self, name):
        return self._patterns.get(name)


# Purpose: Define the function `build_catalog` and its public responsibility.
def build_catalog():
    """Curated catalog covering the main categories from the guide."""
    return Catalog([
        PatternDef("rag", "retrieval", "answers must be grounded in owned documents",
                   "retrieved context can inject content", keywords=["question", "policy", "document"],
                   implementation_refs=["src/rag/pipeline.py"]),
        PatternDef("react", "reasoning", "multi-step tasks needing tools",
                   "runaway loops; needs budgets", keywords=["research", "investigate", "tool"],
                   implementation_refs=["src/core/react_engine.py"]),
        PatternDef("plan_execute", "orchestration", "tasks with known sub-steps",
                   "plan goes stale mid-execution", keywords=["plan", "schedule", "pipeline"],
                   implementation_refs=["src/agents/planner_agent.py"]),
        PatternDef("reflection", "reasoning", "quality-sensitive output",
                   "extra latency; critic over-corrects", keywords=["review", "critique", "verify"],
                   implementation_refs=["src/agents/critic_agent.py"]),
        PatternDef("human_in_the_loop", "safety", "irreversible or high-impact actions",
                   "latency; needs reliable approval channel", human_oversight=True,
                   keywords=["transfer", "approve", "order", "delete"],
                   implementation_refs=["src/core/awareness.py"]),
        PatternDef("guardrails", "safety", "always; mandatory cross-cutting control",
                   "over-blocking legitimate traffic", keywords=["safety", "injection", "pii"],
                   implementation_refs=["src/core/guardrails/pipeline.py"]),
        PatternDef("checkpointing", "resilience", "long-running workflows that must survive restarts",
                   "checkpoints may capture sensitive state", keywords=["long", "resume", "stateful"],
                   implementation_refs=["src/core/graph_engine.py"]),
        PatternDef("multi_model", "resilience", "high-availability requirements",
                   "behavioural drift across providers", keywords=["fallback", "ha", "vendor"],
                   implementation_refs=["src/llm/provider.py"]),
    ])


# Purpose: Define the class `PatternRecommender` and its public responsibility.
class PatternRecommender:
    """Suggest candidate patterns for a task by scoring keyword overlap."""

    def __init__(self, catalog):
        self.catalog = catalog

    def recommend(self, task):
        task_lower = task.lower()
        scored = []
        for pattern in self.catalog.all():
            score = sum(1 for kw in pattern.keywords if kw in task_lower)
            if score:
                scored.append((score, pattern))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [pattern for _, pattern in scored]


# Purpose: Define the class `PatternRegistry` and its public responsibility.
class PatternRegistry:
    """Allowlist gatekeeper; every activation is appended to a JSONL audit file."""

    def __init__(self, catalog, allowlist, audit_path="pattern_audit.jsonl"):
        self.catalog = catalog
        self._allowlist = set(allowlist)
        self._audit_path = audit_path

    def is_approved(self, pattern):
        return pattern in self._allowlist and self.catalog.get(pattern) is not None

    def activate(self, pattern, context="", outcome=""):
        """Record activation; unknown or non-allowlisted patterns raise ValueError."""
        if not self.is_approved(pattern):
            raise ValueError(f"pattern '{pattern}' is not on the enterprise allowlist")
        record = {"pattern": pattern, "context": context, "outcome": outcome,
                  "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        with open(self._audit_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(record, sort_keys=True) + "\n")
        return record

    def stats(self):
        if not os.path.exists(self._audit_path):
            return {"activations": 0, "counts": {}}
        counts = {}
        total = 0
        with open(self._audit_path, encoding="utf-8") as fh:
            for line in fh:
                if line.strip():
                    record = json.loads(line)
                    counts[record["pattern"]] = counts.get(record["pattern"], 0) + 1
                    total += 1
        return {"activations": total, "counts": counts}


def main():
    """Recommend patterns for a task, activate the approved one, and audit it."""
    audit_path = "pattern_audit.jsonl"
    safe_remove(audit_path)

    catalog = build_catalog()
    allowlist = [p.name for p in catalog.all()]   # enterprise approval list
    registry = PatternRegistry(catalog, allowlist, audit_path)

    task = "please approve the transfer order after review"
    recommendations = PatternRecommender(catalog).recommend(task)
    print("recommendations:", [p.name for p in recommendations])

    chosen = recommendations[0].name
    if registry.is_approved(chosen):
        registry.activate(chosen, context=task, outcome="wired into workflow")
    print("activated:", chosen, "| human_oversight:", recommendations[0].human_oversight)
    try:
        registry.activate("self_consistency", context=task)
    except ValueError as exc:
        print("denied:", exc)
    print("audit stats:", registry.stats())
    safe_remove(audit_path)


if __name__ == "__main__":
    main()
```

**What it teaches:**
- The recommender makes the catalog a *decision aid*: keyword scoring surfaces the candidate patterns for a task, and the human picks from the ranked list.
- The allowlist is the enterprise approval; the catalog's `human_oversight` flag tells the team *before* activation that a gate will apply.
- The persisted JSONL audit makes activation history survive restarts — `stats()` re-reads the file rather than memory.
- Denial is loud and specific: `self_consistency` (a real pattern in the production catalog) is still refused here because it is not on *this* allowlist.

---

## 6. Level 3 — Advanced · Very Big (Bank-Grade) Project

**What:** A bank-grade pattern-governance runtime: a categorized catalog, a weighted decision engine, an allowlist that can be audited and mutated, enforced human oversight on high-risk patterns via approval tokens, PII-masked audit logs, and usage metrics.

**Architecture:**

```
bank_catalog() ──► PatternCatalog (grouped by category)
        │                    │
        │                    ▼
        │          DecisionEngine (weighted keyword score)
        │                    │  recommended pattern
        ▼                    ▼
  PatternRegistry ──► activate(pattern, approval_token=?)
        │   human_oversight pattern without token ──► PermissionError
        │   approved ──► activation + audit (PII-masked)
        ▼
  AuditTrail (JSONL, mask before write)  +  stats()
```

Modules: `PatternDef`, `PatternCatalog`, `bank_catalog`, `DecisionEngine`, `AuditTrail`, `PatternRegistry`.

**Key code:**

```python
# AUTO-DOCUMENTATION: logical comments: examples/26-ai-design-patterns/advanced.py
# Purpose: Bank-grade AI design-pattern governance: a categorized catalog, a scoring
#          decision engine, an allowlist that can be audited and mutated, enforced
#          human-oversight on high-risk patterns via approval tokens, PII-masked
#          audit logs, and usage metrics. Pure stdlib.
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


# Purpose: Define the class `PatternDef` and its public responsibility.
class PatternDef:
    """One catalogued pattern with the metadata needed for governance."""

    def __init__(self, name, category, when_to_use, risks, requires_human_oversight=False,
                 keywords=None, implementation_refs=None):
        self.name = name
        self.category = category
        self.when_to_use = when_to_use
        self.risks = risks
        self.requires_human_oversight = requires_human_oversight
        self.keywords = list(keywords or [])
        self.implementation_refs = list(implementation_refs or [])


# Purpose: Define the class `PatternCatalog` and its public responsibility.
class PatternCatalog:
    """Read-only catalog grouped by category (retrieval, reasoning, orchestration,
    safety, resilience)."""

    def __init__(self, patterns):
        self._patterns = {p.name: p for p in patterns}

    def get(self, name):
        return self._patterns.get(name)

    def by_category(self, category):
        return [p for p in self._patterns.values() if p.category == category]

    def all(self):
        return list(self._patterns.values())


# Purpose: Define the function `bank_catalog` and its public responsibility.
def bank_catalog():
    """The approved pattern set for a banking AI platform."""
    return PatternCatalog([
        PatternDef("rag", "retrieval", "ground answers in policy/product documents",
                   "retrieved context injection; access control required",
                   keywords=["question", "policy", "document", "policy"],
                   implementation_refs=["src/rag/pipeline.py"]),
        PatternDef("react", "reasoning", "multi-step reasoning with tools",
                   "runaway loops; needs action allowlist + budgets",
                   keywords=["research", "investigate", "tool"]),
        PatternDef("reflection", "reasoning", "quality-sensitive output that needs critique",
                   "extra latency; critic can over-correct",
                   keywords=["review", "verify", "critique"]),
        PatternDef("plan_execute", "orchestration", "known multi-step tasks",
                   "stale plans when the environment changes",
                   keywords=["plan", "schedule", "pipeline"]),
        PatternDef("human_in_the_loop", "safety", "irreversible or high-impact actions",
                   "latency; unreliable approval channel",
                   requires_human_oversight=True,
                   keywords=["transfer", "approve", "order", "delete"]),
        PatternDef("guardrails", "safety", "mandatory controls on every call",
                   "over-blocking if thresholds are mis-tuned",
                   keywords=["safety", "injection", "pii", "mask"]),
        PatternDef("checkpointing", "resilience", "long workflows surviving restarts",
                   "checkpoints capture sensitive state; protect them",
                   keywords=["long", "resume", "stateful"]),
        PatternDef("multi_model", "resilience", "high availability across vendors",
                   "behavioural drift between providers",
                   keywords=["fallback", "ha", "vendor", "failover"]),
        PatternDef("compensation", "resilience", "reverse partial side effects on failure",
                   "compensation must be idempotent",
                   keywords=["rollback", "partial", "compensat"]),
    ])


# Purpose: Define the class `DecisionEngine` and its public responsibility.
class DecisionEngine:
    """Score catalog patterns against a task description to recommend a design."""

    def __init__(self, catalog):
        self.catalog = catalog

    def score(self, task):
        task_lower = task.lower()
        scored = []
        for pattern in self.catalog.all():
            score = sum(2 if kw in task_lower else 0 for kw in pattern.keywords)
            if score:
                scored.append((score, pattern))
        scored.sort(key=lambda item: item[0], reverse=True)
        return [pattern for _, pattern in scored]


# Purpose: Define the class `AuditTrail` and its public responsibility.
class AuditTrail:
    """Append-only JSONL audit with PII masking applied to every field."""

    CARD_PATTERN = re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\b")

    def __init__(self, path):
        self.path = path

    def mask(self, value):
        return self.CARD_PATTERN.sub("[REDACTED_CARD]", str(value))

    def write(self, event):
        event["ts"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        safe = {k: self.mask(v) for k, v in event.items()}
        with open(self.path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(safe, sort_keys=True) + "\n")


# Purpose: Define the class `PatternRegistry` and its public responsibility.
class PatternRegistry:
    """Governance runtime: allowlist control, activation with enforced human
    oversight, and usage metrics."""

    def __init__(self, catalog, allowlist, audit, required_signer=None):
        self.catalog = catalog
        self._allowlist = set(allowlist)
        self.audit = audit
        self.required_signer = required_signer or "architecture_board"
        self.activations = []

    def is_approved(self, pattern):
        return pattern in self._allowlist and self.catalog.get(pattern) is not None

    def add_to_allowlist(self, pattern, changed_by):
        """Add a pattern; every mutation of the allowlist is itself audited."""
        if self.catalog.get(pattern) is None:
            raise ValueError(f"unknown pattern '{pattern}' cannot be allowlisted")
        self._allowlist.add(pattern)
        self.audit.write({"event": "allowlist_added", "pattern": pattern, "by": changed_by})

    def remove_from_allowlist(self, pattern, changed_by):
        self._allowlist.discard(pattern)
        self.audit.write({"event": "allowlist_removed", "pattern": pattern, "by": changed_by})

    def activate(self, pattern, context="", approval_token=None):
        """Activate a pattern. Patterns flagged for human oversight REQUIRE a valid
        approval token; without one the activation is refused and audited."""
        definition = self.catalog.get(pattern)
        if definition is None or pattern not in self._allowlist:
            self.audit.write({"event": "activation_denied", "pattern": pattern,
                              "reason": "not approved"})
            raise ValueError(f"pattern '{pattern}' is not approved")
        if definition.requires_human_oversight:
            if approval_token != "COMPLIANCE-APPROVED":
                self.audit.write({"event": "activation_denied", "pattern": pattern,
                                  "reason": "human oversight required"})
                raise PermissionError(f"pattern '{pattern}' requires human oversight approval")
        activation = {"pattern": pattern, "context": context,
                      "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}
        self.activations.append(activation)
        self.audit.write({"event": "activated", "pattern": pattern,
                          "requires_human_oversight": definition.requires_human_oversight})
        return activation

    def stats(self):
        counts = {}
        for a in self.activations:
            counts[a["pattern"]] = counts.get(a["pattern"], 0) + 1
        by_category = {}
        for name in self._allowlist:
            definition = self.catalog.get(name)
            if definition:
                by_category.setdefault(definition.category, []).append(name)
        return {"allowlist_size": len(self._allowlist),
                "allowlist_by_category": by_category,
                "activations": len(self.activations), "counts": counts}


def main():
    """Recommend a pattern, show oversight enforcement, then a clean activation."""
    audit = AuditTrail("pattern_gov_audit.jsonl")
    catalog = bank_catalog()
    allowlist = [p.name for p in catalog.all()]
    registry = PatternRegistry(catalog, allowlist, audit)

    task = "review and approve the transfer order after masking PII"
    recommendation = DecisionEngine(catalog).score(task)[0]
    print("recommended:", recommendation.name, "| category:", recommendation.category,
          "| oversight required:", recommendation.requires_human_oversight)

    try:
        registry.activate(recommendation.name, context=task)   # no approval token
    except PermissionError as exc:
        print("oversight gate:", exc)
    activation = registry.activate(recommendation.name, context=task,
                                   approval_token="COMPLIANCE-APPROVED")
    print("activated:", activation["pattern"])
    print("stats:", registry.stats())
    safe_remove("pattern_gov_audit.jsonl")


if __name__ == "__main__":
    main()
```

**Compliance, cost & SLO:**
- **MAS model-risk / audit:** every event — `activation_denied`, `activated`, `allowlist_added`, `allowlist_removed` — is written to the append-only JSONL audit; denials carry the reason so "why was this refused" is answerable.
- **IM8 / change control:** allowlist mutations (`add_to_allowlist`, `remove_from_allowlist`) are audited with the actor (`changed_by`), and the default signer is the `architecture_board`.
- **PDPA / PCI-DSS:** `AuditTrail.mask` redacts card patterns (`[REDACTED_CARD]`) in every field before a line is written, so even a task description containing a card number cannot leak.
- **Cost controls:** human-oversight enforcement is the cost control — a high-risk pattern cannot be switched on casually, and every denied activation is evidence for the architecture board.
- **SLO targets:** P99 activation decision < 10 ms in-process; 100% of activations and denials audited; 0% of oversight-required patterns activated without an approval token; allowlist mutations always attributed.

**What it teaches:**
- Oversight is enforced *inside* `activate`, not in the caller — any driver of the registry gets the gate.
- Denial and activation are both first-class audit events; the audit trail records `requires_human_oversight` on the activation so the risk posture is captured at the moment of use.
- The weighted scorer (2 points per keyword) gives the decision engine more separation than a plain overlap count.
- `stats()` breaks the allowlist down by category, turning the registry into a governance dashboard, not just a gate.

---

## 7. Simple vs Medium vs Very Big

| Dimension | Simple | Medium | Very Big |
|---|---|---|---|
| **Scale** | One catalog, one registry | Catalog + recommender, single process | Multi-team platform with audited allowlist governance |
| **Architecture** | `is_approved` + `activate` | Catalog + recommender + JSONL audit | Catalog + decision engine + oversight gate + audited mutations |
| **Dependencies** | `time` (stdlib) | `json`, `os`, `time` (stdlib) | `json`, `os`, `re`, `time` (stdlib; prod adds secrets/queue) |
| **Latency** | Microseconds | Sub-millisecond | P99 activation < 10 ms; oversight adds board latency |
| **Reliability** | In-memory records | Persisted audit file | PII-masked audit + audited allowlist mutations |
| **Compliance** | N/A | Activation audit trail | Oversight tokens + attribution + architecture-decision log |
| **Cost** | N/A | N/A | Oversight gates stop uncontrolled high-risk rollout |
| **Team size** | 1 developer | Small team | Architecture board + platform + risk |
| **Observability** | Print statements | `stats()` from audit file | Per-category allowlist + activation metrics |

---

## 8. Verification

```powershell
python -m compileall -q examples/26-ai-design-patterns
python examples/26-ai-design-patterns/simple.py
python examples/26-ai-design-patterns/medium.py
python examples/26-ai-design-patterns/advanced.py
```

Expected output (simple — approved activation, loud denial, stats):

```
rag activated
denied: pattern 'autogen' is not on the enterprise allowlist
stats: {'approved': ['guardrails', 'rag', 'react'], 'activations': 1, 'counts': {'rag': 1}}
```

Expected output (medium — recommender ranks the high-impact pattern first):

```
recommendations: ['human_in_the_loop', 'reflection']
activated: human_in_the_loop | human_oversight: True
denied: pattern 'self_consistency' is not on the enterprise allowlist
audit stats: {'activations': 1, 'counts': {'human_in_the_loop': 1}}
```

Expected output (advanced — oversight gate blocks the token-less activation):

```
recommended: human_in_the_loop | category: safety | oversight required: True
oversight gate: pattern 'human_in_the_loop' requires human oversight approval
activated: human_in_the_loop
stats: {'allowlist_size': 9, 'allowlist_by_category': {'safety': ['human_in_the_loop', 'guardrails'], 'resilience': ['multi_model', 'compensation', 'checkpointing'], 'orchestration': ['plan_execute'], 'reasoning': ['reflection', 'react'], 'retrieval': ['rag']}, 'activations': 1, 'counts': {'human_in_the_loop': 1}}
```

The repository-wide suite also covers the production engine: `python -m pytest -q` and `python -m compileall -q src`.
