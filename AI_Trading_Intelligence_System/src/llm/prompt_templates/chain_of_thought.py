"""Chain-of-Thought Prompting — Step-by-step reasoning before final answer."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/chain_of_thought.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.


# Purpose: Define the class `ChainOfThoughtTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ChainOfThoughtTemplate:
    description = "Encourages step-by-step reasoning, breaking complex problems into logical steps."

    def render(self, task: str = "", context: str = "", steps: int = 5, **kwargs) -> str:
        parts = []
        if context:
            parts.append(f"Context: {context}")
        parts.append(f"Task: {task}")
        parts.append(f"\nLet's think through this step by step:")
        parts.append(f"Step 1: Identify the key components of the problem.")
        parts.append(f"Step 2: Analyze the relationships between components.")
        parts.append(f"Step 3: Consider any constraints or requirements.")
        parts.append(f"Step 4: Develop a solution approach.")
        parts.append(f"Step 5: Synthesize findings into a final answer.\n")
        parts.append("Reasoning:")
        return "\n".join(parts)
