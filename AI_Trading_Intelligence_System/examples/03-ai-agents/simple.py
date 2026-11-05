# AUTO-DOCUMENTATION: logical comments: examples/03-ai-agents/simple.py
# Purpose: Minimal AI Agent — a ReAct loop driven by a scripted LLM that
# reasons, calls a tool, observes the result, and produces a final answer.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import re
from typing import Callable, Dict, List


# Purpose: Define the class `Tool` and its public responsibility.
# Important: A tool is the only executable surface an agent has; keep the set
# small and each tool clearly described so the LLM can pick correctly.
class Tool:
    """A named callable the agent may invoke, with a description the LLM sees."""

    def __init__(self, name: str, description: str, func: Callable):
        self.name = name
        self.description = description
        self.func = func

    def __call__(self, **kwargs) -> object:
        return self.func(**kwargs)


# Purpose: Define the class `ScriptedLLM` and its public responsibility.
# Important: Stands in for a real model so the loop is deterministic and testable;
# it parses the task into a fixed plan and emits one decision per step.
class ScriptedLLM:
    """Fake LLM. Reads a left-to-right arithmetic expression such as
    'evaluate 2 + 3 * 4' and emits one ReAct decision per reasoning step.
    The observation string tells it how many steps have completed."""

    _OPS = {"+": "add", "*": "multiply"}

    def call(self, task: str, observation: str = "") -> Dict[str, object]:
        tokens = re.findall(r"\d+|[+*]", task)
        operands = [int(t) for t in tokens if t.isdigit()]
        ops = [t for t in tokens if t in self._OPS]

        match = re.search(r"step (\d+) -> (-?\d+)", observation)
        step = int(match.group(1)) if match else 0
        current = int(match.group(2)) if match else operands[0]

        if step >= len(ops):
            # Enough evidence gathered; the loop may terminate.
            return {
                "thought": "All arithmetic steps completed; answering now.",
                "action": "final_answer",
                "action_input": {"answer": current},
            }

        op = ops[step]
        nxt = operands[step + 1]
        return {
            "thought": f"Step {step + 1}: apply {op} to {current} and {nxt}.",
            "action": self._OPS[op],
            "action_input": {"a": current, "b": nxt},
        }


# Purpose: Define the class `ReActAgent` and its public responsibility.
# Important: The loop is bounded by max_steps so a misbehaving model cannot run
# forever; observations are plain text fed back into the next reasoning step.
class ReActAgent:
    """Tiny ReAct agent: perceive (task) -> reason (scripted) -> act (tool) ->
    observe (result) -> decide, repeating until it emits final_answer."""

    def __init__(self, name: str, tools: Dict[str, Tool], llm: ScriptedLLM):
        self.name = name
        self.tools = tools
        self.llm = llm
        self.trace: List[Dict[str, object]] = []

    def act(self, action: str, action_input: Dict[str, object]) -> str:
        tool = self.tools.get(action)
        if tool is None:
            return f"error: tool '{action}' unknown"
        try:
            return str(tool(**action_input))
        except Exception as exc:
            return f"error: {exc}"

    def run(self, task: str, max_steps: int = 8) -> object:
        observation = ""
        for step in range(1, max_steps + 1):
            decision = self.llm.call(task, observation)
            self.trace.append({"step": step, "thought": decision["thought"]})
            print(f"  thought: {decision['thought']}")

            if decision["action"] == "final_answer":
                answer = decision["action_input"]["answer"]
                self.trace[-1]["answer"] = answer
                print(f"  FINAL: {answer}")
                return answer

            result = self.act(decision["action"], decision["action_input"])
            observation = f"step {step} -> {result}"
            self.trace[-1].update(
                action=decision["action"],
                action_input=decision["action_input"],
                observation=result,
            )
            print(f"  ACTION: {decision['action']}({decision['action_input']}) -> {result}")

        raise RuntimeError(f"agent reached max_steps={max_steps} without an answer")


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point exposing the loop end-to-end.
def main() -> None:
    tools = {
        "add": Tool("add", "add two numbers", lambda a, b: a + b),
        "multiply": Tool("multiply", "multiply two numbers", lambda a, b: a * b),
    }
    agent = ReActAgent("calculator", tools, ScriptedLLM())
    task = "evaluate 2 + 3 * 4"
    print(f"AI Agent '{agent.name}': {task}")
    answer = agent.run(task)
    print(f"Final answer: {answer}")
    print(f"Steps traced: {len(agent.trace)}")


if __name__ == "__main__":
    main()
