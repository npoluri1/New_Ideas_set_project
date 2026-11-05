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
