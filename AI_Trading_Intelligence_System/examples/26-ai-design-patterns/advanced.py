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
