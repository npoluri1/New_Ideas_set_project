# AUTO-DOCUMENTATION: logical comments: examples/18-agent-loops/simple.py
# Purpose: Minimal agent loop (Reason -> Act -> Observe) with state fingerprints,
#          repeat detection, oscillation guard, and an iteration budget, all in
#          pure stdlib. Mirrors src/core/loops.py::VisitedStateRegistry.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json


# Purpose: Define the class `VisitedStateRegistry` and its public responsibility.
class VisitedStateRegistry:
    """Detects when an agent loop revisits the same state (no-progress work).

    Each state is fingerprinted from a canonical form of the loop's inputs. If the
    same fingerprint repeats within the window, the agent is spinning and must stop.
    """

    def __init__(self, window=4):
        self._seen = []
        self._window = window

    def fingerprint(self, **parts):
        """Stable fingerprint; keys are sorted so ordering never changes the hash."""
        return json.dumps(parts, sort_keys=True, default=str)

    def record(self, fp):
        """Record a visited state; return True if it is a repeat within the window."""
        is_repeat = fp in self._seen[-self._window:]
        self._seen.append(fp)
        return is_repeat

    def detect_oscillation(self, fp):
        """Detect A -> B -> A -> B alternation in the most recent states."""
        tail = self._seen[-self._window:]
        if len(tail) < self._window:
            return False
        return tail[0] == tail[2] and tail[1] == tail[3] and tail[0] != tail[1]


# Purpose: Define the function `run_agent_loop` and its public responsibility.
def run_agent_loop(task, think_fn, act_fn, max_iterations=6, registry=None):
    """Run a bounded Reason->Act->Observe agent loop.

    `think_fn(task, args) -> (action, action_input)`, `act_fn(action, action_input)
    -> observation`. Each iteration fingerprints (action, observation); repeating the
    same state or oscillating between two states terminates the loop.
    """
    registry = registry or VisitedStateRegistry()
    args = {"task": task}
    for iteration in range(1, max_iterations + 1):
        action, action_input = think_fn(task, args)
        if action == "final_answer":
            return {"iteration": iteration, "status": "completed",
                    "answer": action_input.get("answer"), "trace": registry._seen}
        observation = act_fn(action, action_input)
        fp = registry.fingerprint(action=action, observation=observation)
        if registry.detect_oscillation(fp):
            return {"iteration": iteration, "status": "oscillating",
                    "answer": None, "trace": registry._seen}
        if registry.record(fp):
            return {"iteration": iteration, "status": "stuck_revisiting_state",
                    "answer": None, "trace": registry._seen}
        args["last_observation"] = observation
    return {"iteration": max_iterations, "status": "budget_exceeded", "answer": None,
            "trace": registry._seen}


def main():
    """Show a healthy loop that converges and a broken one that oscillates."""

    # Purpose: Healthy agent: asks for the quote, then answers (converges).
    def healthy_think(task, args):
        if not args.get("last_observation"):
            return "get_quote", {"symbol": "SPY"}
        return "final_answer", {"answer": args["last_observation"]}

    def healthy_act(action, action_input):
        if action == "get_quote":
            return "quote 401.20 for SPY"
        return "unknown action"

    good = run_agent_loop("price SPY", healthy_think, healthy_act)
    print("healthy:", good["status"], good["answer"])

    # Purpose: Broken agent: alternates between two tools forever (A-B-A-B).
    def wobbly_think(task, args):
        toggle = args.get("toggle", 0) + 1
        args["toggle"] = toggle
        return ("ping", {}) if toggle % 2 else ("pong", {})

    def wobbly_act(action, action_input):
        return f"{action} done"

    bad = run_agent_loop("stuck task", wobbly_think, wobbly_act)
    print("broken:", bad["status"], "at iteration", bad["iteration"])


if __name__ == "__main__":
    main()
