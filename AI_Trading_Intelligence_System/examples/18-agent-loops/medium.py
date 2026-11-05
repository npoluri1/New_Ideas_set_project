# AUTO-DOCUMENTATION: logical comments: examples/18-agent-loops/medium.py
# Purpose: Realistic agent loop slice: a research agent with a governed tool
#          registry, working memory, token/cost accounting, oscillation guard,
#          retry with backoff, and JSON checkpoint persistence. Pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import os
import random
import re
import time


# Purpose: Define the class `AgentConfig` and its public responsibility.
class AgentConfig:
    """Per-run budget and operational knobs (mirrors LoopBudget)."""

    def __init__(self, max_iterations=8, max_tokens=6000, max_cost_usd=0.25,
                 backoff_seconds=0.02, checkpoint_path="agent_checkpoint.json"):
        self.max_iterations = max_iterations
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd
        self.backoff_seconds = backoff_seconds
        self.checkpoint_path = checkpoint_path


# Purpose: Define the class `ToolRegistry` and its public responsibility.
class ToolRegistry:
    """Allowlisted tool surface: the agent can only invoke registered tools."""

    def __init__(self):
        self._tools = {}

    def register(self, name, fn, description=""):
        self._tools[name] = (fn, description)

    def descriptions(self):
        return "\n".join(f"- {n}: {d}" for n, (f, d) in self._tools.items())

    def call(self, name, **kwargs):
        if name not in self._tools:
            return f"error: tool '{name}' not in allowlist"
        try:
            return str(self._tools[name][0](**kwargs))
        except Exception as exc:
            return f"error: {exc}"


# Purpose: Define the class `AgentMemory` and its public responsibility.
class AgentMemory:
    """Small working-memory buffer carried across iterations."""

    def __init__(self, capacity=5):
        self.capacity = capacity
        self._entries = []

    def push(self, entry):
        self._entries.append(entry)
        self._entries = self._entries[-self.capacity:]

    def recall(self):
        return list(self._entries)


# Purpose: Define the class `CheckpointStore` and its public responsibility.
class CheckpointStore:
    """Persist agent loop state so a run survives restarts."""

    def __init__(self, path):
        self.path = path

    def save(self, state):
        with open(self.path, "w", encoding="utf-8") as fh:
            json.dump(state, fh, indent=2, sort_keys=True)

    def load(self):
        if not os.path.exists(self.path):
            return None
        try:
            with open(self.path, "r", encoding="utf-8") as fh:
                return json.load(fh)
        except (json.JSONDecodeError, OSError):
            return None

    def clear(self):
        """Delete the checkpoint, retrying briefly to ride out Windows locks."""
        for _ in range(5):
            try:
                os.remove(self.path)
                return
            except FileNotFoundError:
                return
            except PermissionError:
                time.sleep(0.05)


# Purpose: Define the class `ResearchAgent` and its public responsibility.
class ResearchAgent:
    """Deterministic policy agent: search -> compute -> answer, with the loop
    guarded by fingerprints, budgets, retries, and checkpoints."""

    def __init__(self, config, tools, memory, store, failure_rate=0.3):
        self.config = config
        self.tools = tools
        self.memory = memory
        self.store = store
        self.failure_rate = failure_rate

    def think(self, args):
        """Policy: returns (action, action_input, tokens, cost)."""
        phase = args.get("phase", "search")
        if phase == "search":
            return "search", {"query": args["task"]}, 200, 0.02
        if phase == "extract":
            return "extract", {"text": args.get("observation", "")}, 150, 0.015
        return "final_answer", {"answer": args.get("result")}, 100, 0.01

    def run(self, task):
        """Execute the guarded loop and return the final state."""
        state = self.store.load() or {
            "task": task, "iteration": 0, "tokens": 0, "cost_usd": 0.0,
            "status": "running", "fingerprints": [], "result": None,
        }
        args = {"task": task, "phase": "search"}
        while state["iteration"] < self.config.max_iterations:
            state["iteration"] += 1
            action, action_input, tokens, cost = self.think(args)
            state["tokens"] += tokens
            state["cost_usd"] += cost
            if state["cost_usd"] > self.config.max_cost_usd:
                state["status"] = "budget_exceeded"
                break
            if state["tokens"] > self.config.max_tokens:
                state["status"] = "token_budget_exceeded"
                break

            if action == "final_answer":
                state["result"] = action_input.get("answer")
                state["status"] = "completed"
                break

            # Purpose: Tool calls may fail transiently; retry with bounded backoff.
            observation = None
            for attempt in range(3):
                if random.random() < self.failure_rate:
                    time.sleep(self.config.backoff_seconds * (2 ** attempt))
                    continue
                observation = self.tools.call(action, **action_input)
                break
            if observation is None:
                state["status"] = "aborted_tool_unavailable"
                break

            self.memory.push({"step": state["iteration"], "action": action,
                              "observation": observation})
            args["observation"] = observation

            # Purpose: Fingerprint (action, observation); repeating or oscillating
            # between two states means the agent is making no progress.
            fp = json.dumps({"action": action, "observation": observation}, sort_keys=True)
            fps = state["fingerprints"]
            if len(fps) >= 4 and fps[-4] == fps[-2] and fps[-3] == fps[-1] and fps[-4] != fps[-3]:
                state["status"] = "oscillating"
                break
            if fp in fps[-4:]:
                state["status"] = "stuck_revisiting_state"
                break
            fps.append(fp)

            # Purpose: Interpret the observation and advance the phase machine.
            if action == "search":
                args["phase"] = "extract"
            elif action == "extract":
                match = re.search(r"\d+", observation)
                args["result"] = str(int(match.group()) * 2) if match else "n/a"
                args["phase"] = "answer"
            self.store.save(state)  # checkpoint after every observable step
        self.store.save(state)
        return state


def main():
    """Run the research agent end to end and print its trace."""
    config = AgentConfig()
    store = CheckpointStore(config.checkpoint_path)
    store.clear()

    tools = ToolRegistry()
    tools.register("search", lambda query: "market_data: 21", "search the market feed")
    tools.register("extract", lambda text: f"parsed {len(text)} chars", "parse text")
    agent = ResearchAgent(config, tools, AgentMemory(), store, failure_rate=0.25)
    result = agent.run("analyze symbol SPY")
    print("status:", result["status"])
    print("result:", result["result"])
    print("tokens:", result["tokens"], "cost_usd:", round(result["cost_usd"], 4))
    print("fingerprints:", len(result["fingerprints"]))
    store.clear()


if __name__ == "__main__":
    main()
