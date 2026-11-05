# AUTO-DOCUMENTATION: logical comments: examples/36-looping/simple.py
# Purpose: Minimal demonstration of a budgeted loop: iteration, wall-clock, token,
#          and cost (USD) limits, all in pure stdlib (mirrors src/core/loops.py).
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import time


# Purpose: Define the class `LoopBudget` and its public responsibility.
# Important: Keep the same four hard limits as src/core/loops.py::LoopBudget so the
#            pattern transfers directly to the production engine.
class LoopBudget:
    """Hard limits that terminate a loop before it spins or overspends."""

    def __init__(self, max_iterations=10, max_seconds=30.0, max_tokens=8000, max_cost_usd=0.5):
        self.max_iterations = max_iterations
        self.max_seconds = max_seconds
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd


# Purpose: Define the class `LoopResult` and its public responsibility.
class LoopResult:
    """Snapshot of a finished run: why it stopped and what it cost."""

    def __init__(self, iterations, tokens_used, cost_usd, status, reason, elapsed_ms):
        self.iterations = iterations
        self.tokens_used = tokens_used
        self.cost_usd = cost_usd
        self.status = status
        self.reason = reason
        self.elapsed_ms = elapsed_ms

    def __repr__(self):
        return (f"LoopResult(status={self.status}, reason={self.reason!r}, "
                f"iterations={self.iterations}, tokens={self.tokens_used}, "
                f"cost_usd={self.cost_usd:.4f}, elapsed_ms={self.elapsed_ms:.1f})")


# Purpose: Run `step_fn` under a budget, accounting tokens and cost each iteration.
# Important: `step_fn(iteration, args) -> (done, step_dict)`; the step dict may carry
#            `tokens`, `cost_usd` deltas and an `args` replacement for the next pass.
def run_loop(budget, step_fn, initial_args=None):
    """Execute a step function until it converges or a budget is exhausted."""
    start = time.monotonic()
    args = dict(initial_args or {})
    iterations = 0
    tokens = 0
    cost = 0.0
    while iterations < budget.max_iterations:
        if time.monotonic() - start > budget.max_seconds:
            return LoopResult(iterations, tokens, cost, "budget_exceeded", "wall-clock timeout",
                              (time.monotonic() - start) * 1000)
        iterations += 1
        done, step = step_fn(iterations, args)
        tokens += int(step.get("tokens", 0))
        cost += float(step.get("cost_usd", 0.0))
        if cost > budget.max_cost_usd:
            return LoopResult(iterations, tokens, cost, "budget_exceeded", "cost budget exceeded",
                              (time.monotonic() - start) * 1000)
        if tokens > budget.max_tokens:
            return LoopResult(iterations, tokens, cost, "budget_exceeded", "token budget exceeded",
                              (time.monotonic() - start) * 1000)
        if isinstance(step.get("args"), dict):
            args.update(step["args"])
        if done:
            return LoopResult(iterations, tokens, cost, "completed", "converged",
                              (time.monotonic() - start) * 1000)
    return LoopResult(iterations, tokens, cost, "budget_exceeded", "max_iterations reached",
                      (time.monotonic() - start) * 1000)


def main():
    """Run the same loop twice: once that converges, once that blows its cost budget."""

    # Purpose: Demonstrate a converging loop; each step burns tokens and money.
    def converge_step(iteration, args):
        value = args.get("value", 0) + 1
        return value >= 5, {"value": value, "tokens": 100, "cost_usd": 0.01}

    # Purpose: Demonstrate a runaway loop whose spend exceeds the cost budget first.
    def spend_step(iteration, args):
        return False, {"tokens": 4000, "cost_usd": 0.25}

    converged = run_loop(LoopBudget(max_iterations=10, max_cost_usd=0.05), converge_step, {"value": 0})
    overspent = run_loop(LoopBudget(max_iterations=100, max_cost_usd=0.4), spend_step)
    print("converged:", converged)
    print("overspent:", overspent)


if __name__ == "__main__":
    main()
