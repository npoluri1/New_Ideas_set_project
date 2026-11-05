"""ReAct Prompting — Reasoning + Acting in an interleaved loop."""
# AUTO-DOCUMENTATION: logical comments: src/llm/prompt_templates/react.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.


# Purpose: Define the class `ReActTemplate` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ReActTemplate:
    description = "Interleaves reasoning (Thought) with actions (Action) and observations (Observation)."

    def render(self, task: str = "", tools: str = "", context: str = "", **kwargs) -> str:
        parts = []
        if context:
            parts.append(f"Context: {context}")
        parts.append(f"Task: {task}")
        if tools:
            parts.append(f"\nAvailable Tools:\n{tools}")
        parts.append("\nUse the following format:")
        parts.append("Thought: [Your reasoning about what to do next]")
        parts.append("Action: [Tool name to use]")
        parts.append("Action Input: [Input for the tool as JSON]")
        parts.append("Observation: [Result of the action]")
        parts.append("... (repeat Thought/Action/Action Input/Observation as needed)")
        parts.append("Thought: I now know the final answer.")
        parts.append("Final Answer: [Your final answer]\n")
        parts.append("Begin!\n\nThought:")
        return "\n".join(parts)
