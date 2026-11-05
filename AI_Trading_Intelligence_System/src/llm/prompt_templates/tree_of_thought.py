"""Tree-of-Thought Prompting — Explore multiple reasoning branches."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/tree_of_thought.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import List


# Purpose: Define the class `TreeOfThoughtTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TreeOfThoughtTemplate:
    description = "Explores multiple reasoning paths simultaneously, evaluates each, and selects the best."

    def render(self, task: str = "", branches: int = 3, context: str = "", **kwargs) -> str:
        parts = []
        if context:
            parts.append(f"Context: {context}")
        parts.append(f"Task: {task}")
        parts.append(f"\nExplore {branches} different approaches:\n")
        for i in range(1, branches + 1):
            parts.append(f"Approach {i}:")
            parts.append(f"  - Initial thought: ...")
            parts.append(f"  - Reasoning path: ...")
            parts.append(f"  - Potential outcome: ...")
            parts.append(f"  - Confidence: ...\n")
        parts.append("Evaluation: Compare all approaches and select the best one with justification.")
        return "\n".join(parts)
