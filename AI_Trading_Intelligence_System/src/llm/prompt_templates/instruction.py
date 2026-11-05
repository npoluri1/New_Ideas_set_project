"""Instruction Template — System prompt engineering with role, constraints, and output format."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/instruction.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.


# Purpose: Define the class `InstructionTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class InstructionTemplate:
    description = "Structured instruction following with system prompt, role definition, constraints, and output format."

    def render(self, task: str = "", role: str = "expert assistant", constraints: str = "",
               output_format: str = "markdown", context: str = "", **kwargs) -> str:
        parts = [f"You are a {role}."]
        if context:
            parts.append(f"\nContext: {context}")
        if constraints:
            parts.append(f"\nConstraints:\n{constraints}")
        parts.append(f"\nTask: {task}")
        parts.append(f"\nRespond in {output_format} format. Be precise and thorough.")
        return "\n".join(parts)
