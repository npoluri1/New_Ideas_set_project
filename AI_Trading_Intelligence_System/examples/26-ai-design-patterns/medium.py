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
