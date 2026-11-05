"""Self-Consistency Prompting — Generate multiple reasoning paths, then majority vote."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/self_consistency.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import List


# Purpose: Define the class `SelfConsistencyTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SelfConsistencyTemplate:
    description = "Generates multiple independent reasoning paths and selects the most consistent answer."

    def render(self, task: str = "", num_paths: int = 3, context: str = "", **kwargs) -> str:
        parts = []
        if context:
            parts.append(f"Context: {context}")
        parts.append(f"Task: {task}")
        parts.append(f"\nGenerate {num_paths} independent reasoning paths:\n")
        for i in range(1, num_paths + 1):
            parts.append(f"Path {i}:")
            parts.append(f"  Reasoning: ...")
            parts.append(f"  Answer: ...\n")
        parts.append(f"After generating all paths, identify the answer that appears most frequently")
        parts.append(f"across all paths. If answers differ, explain which is most reliable and why.")
        parts.append(f"\nConsensus Answer:")
        return "\n".join(parts)
