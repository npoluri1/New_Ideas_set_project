# AUTO-DOCUMENTATION: logical comments: examples/08-multi-agents/simple.py
# Purpose: Minimal multi-agent collaboration — two specialist agents that work
# together, first sequentially (hand-off, each building on the previous output)
# and then in parallel (independent work merged), using only the stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
# behavior, and entry points expose it.

import threading
import time
from typing import Dict, List


# Purpose: Define the class `Agent` and its public responsibility.
# Important: Each agent is a single specialist with one job; coordination is done
# by the caller, which is the essence of multi-agent systems.
class Agent:
    """One specialist worker. `handle()` receives a message and returns a reply."""

    def __init__(self, name: str, role: str):
        self.name = name
        self.role = role

    def handle(self, message: str) -> str:
        time.sleep(0.05)  # simulate latency so parallelism is visible
        return f"[{self.role}] {message} -> processed by {self.name}"


# Purpose: Define the function `run_sequential` and its public responsibility.
# Important: Hand-off pattern: output of agent N becomes the input of agent N+1;
# the final result depends on the whole chain.
def run_sequential(agents: List[Agent], seed: str) -> List[Dict[str, str]]:
    transcript: List[Dict[str, str]] = []
    message = seed
    for agent in agents:
        reply = agent.handle(message)
        transcript.append({"agent": agent.name, "input": message, "output": reply})
        message = reply
    return transcript


# Purpose: Define the function `run_parallel` and its public responsibility.
# Important: Each agent works on the same task independently; results are merged
# afterwards. Threads let independent agents overlap their latency.
def run_parallel(agents: List[Agent], task: str) -> List[Dict[str, str]]:
    results: List[Dict[str, str]] = [None] * len(agents)

    def worker(index: int, agent: Agent) -> None:
        results[index] = {"agent": agent.name, "output": agent.handle(task)}

    threads = [threading.Thread(target=worker, args=(i, a)) for i, a in enumerate(agents)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    return results


# Purpose: Define the function `main` and its public responsibility.
# Important: Entry point demonstrating both coordination patterns.
def main() -> None:
    researcher = Agent("researcher", "market-research")
    writer = Agent("writer", "research-brief")

    print("SEQUENTIAL (hand-off):")
    for entry in run_sequential([researcher, writer], "Bond market liquidity"):
        print(f"  {entry['agent']:>10}: {entry['output'][:70]}")

    print("PARALLEL (merged):")
    for entry in run_parallel([researcher, writer], "FX vol spike"):
        print(f"  {entry['agent']:>10}: {entry['output'][:70]}")


if __name__ == "__main__":
    main()
