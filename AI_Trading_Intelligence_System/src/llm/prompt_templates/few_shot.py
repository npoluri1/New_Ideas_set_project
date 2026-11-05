"""Few-Shot Prompting — Provide examples before the actual task."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/few_shot.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from typing import List, Tuple


# Purpose: Define the class `FewShotTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class FewShotTemplate:
    description = "Provides input-output examples to guide the model before the actual task."

    def render(self, task: str = "", examples: List[Tuple[str, str]] = None, context: str = "", **kwargs) -> str:
        parts = []
        if context:
            parts.append(f"Context: {context}")
        if examples:
            parts.append("Examples:")
            for i, (inp, out) in enumerate(examples, 1):
                parts.append(f"Example {i}:\nInput: {inp}\nOutput: {out}")
        parts.append(f"Now, given the following input, provide the output:\nInput: {task}\nOutput:")
        return "\n\n".join(parts)
