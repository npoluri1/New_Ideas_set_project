# AUTO-DOCUMENTATION: logical comments: examples/36-looping/medium.py
# Purpose: Realistic product slice of a budgeted loop: a market-data refresh loop
#          with configuration, transient-error backoff, and JSON checkpoint
#          persistence, all in pure stdlib.
# Execution guide: imports/configuration load first, declarations define reusable
#                  behavior, and the __main__ entry point exposes it.

import json
import os
import random
import time


# Purpose: Define the class `LoopConfig` and its public responsibility.
class LoopConfig:
    """Configuration for the refresh loop; mirrors LoopBudget from src/core/loops.py."""

    def __init__(self, max_cycles=6, max_tokens=12000, max_cost_usd=0.30,
                 backoff_seconds=0.05, checkpoint_path="loop_checkpoint.json"):
        self.max_cycles = max_cycles
        self.max_tokens = max_tokens
        self.max_cost_usd = max_cost_usd
        self.backoff_seconds = backoff_seconds
        self.checkpoint_path = checkpoint_path


# Purpose: Define the class `CheckpointStore` and its public responsibility.
class CheckpointStore:
    """Persist loop state to disk so a failed run can resume where it stopped."""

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


# Purpose: Define the class `MarketDataFetcher` and its public responsibility.
class MarketDataFetcher:
    """Mock upstream that returns a fresh price quote; ~1 in 5 calls fail transiently.

    The random failure models an unreliable external provider so the loop must
    distinguish a transient error (retry with backoff) from no-progress work.
    """

    def __init__(self, symbol="SPY", failure_rate=0.2):
        self.symbol = symbol
        self.failure_rate = failure_rate
        self.calls = 0

    def fetch(self):
        self.calls += 1
        if random.random() < self.failure_rate:
            raise ConnectionError("upstream timeout")
        return {"symbol": self.symbol, "price": round(400 + self.calls * 1.5, 2),
                "ts": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}


# Purpose: Define the class `RefreshLoop` and its public responsibility.
class RefreshLoop:
    """Governed loop: each cycle fetches data, accounts cost, persists a checkpoint,
    and backs off with jitter after transient errors. Never runs unbounded."""

    def __init__(self, config, fetcher, store):
        self.config = config
        self.fetcher = fetcher
        self.store = store

    def run(self, task):
        """Execute the loop; returns a summary dict with accounting and state."""
        state = self.store.load() or {"task": task, "cycle": 0, "tokens": 0,
                                      "cost_usd": 0.0, "prices": [], "status": "running"}
        failures_in_a_row = 0
        while state["cycle"] < self.config.max_cycles:
            state["cycle"] += 1
            state["tokens"] += 350
            state["cost_usd"] += 0.02
            if state["cost_usd"] > self.config.max_cost_usd:
                state["status"] = "budget_exceeded"
                break
            if state["tokens"] > self.config.max_tokens:
                state["status"] = "token_budget_exceeded"
                break
            try:
                quote = self.fetcher.fetch()
            except ConnectionError:
                failures_in_a_row += 1
                # Bounded backoff with jitter avoids thundering-herd retries.
                time.sleep(self.config.backoff_seconds * random.uniform(0.5, 1.5))
                if failures_in_a_row >= 3:
                    state["status"] = "aborted_upstream_unhealthy"
                    break
                continue
            failures_in_a_row = 0
            state["prices"].append(quote)
            # Persist a per-cycle checkpoint so an aborted run can resume.
            self.store.save(state)
            if len(state["prices"]) >= 4:
                state["status"] = "completed"
                break
        self.store.save(state)
        return state


def main():
    """Run the refresh loop twice to prove resume-from-checkpoint works."""
    cfg = LoopConfig()
    store = CheckpointStore(cfg.checkpoint_path)
    store.clear()

    first = RefreshLoop(cfg, MarketDataFetcher(), store).run("refresh SPY")
    print("first run:", first["status"], "cycles:", first["cycle"], "prices:", len(first["prices"]))

    if first["status"] in ("aborted_upstream_unhealthy", "budget_exceeded", "token_budget_exceeded"):
        # Second run picks up from the persisted checkpoint rather than restarting.
        resumed = RefreshLoop(cfg, MarketDataFetcher(), store).run("refresh SPY")
        print("resumed:", resumed["status"], "cycles:", resumed["cycle"], "prices:", len(resumed["prices"]))
    store.clear()


if __name__ == "__main__":
    main()
