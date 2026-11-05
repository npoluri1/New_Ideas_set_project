"""Zero-Shot Prompting — No examples, direct task execution."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/zero_shot.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.


# Purpose: Define the class `ZeroShotTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ZeroShotTemplate:
    description = "Direct task execution without examples. Simplest prompting strategy."

    def render(self, task: str = "", context: str = "", **kwargs) -> str:
        parts = []
        if context:
            parts.append(f"Context: {context}")
        parts.append(f"Task: {task}")
        parts.append("Provide a direct, accurate response.")
        return "\n\n".join(parts)
