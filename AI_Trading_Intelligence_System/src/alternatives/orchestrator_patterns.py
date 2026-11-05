"""
orchestrator_patterns.py — Five **alternative multi-agent patterns** alongside
the 5 patterns already in ``src/agents/orchestrator.py``.

Why alternatives?
----------------
The original orchestrator covers *hierarchical*, *parallel*, *sequential*,
*federated*, and *debate* patterns. These alternatives cover patterns that
have become standard since 2024:

* **Swarm** — dynamic handoffs (OpenAI Swarm pattern)
* **GroupChat** — AutoGen-style auto-managed chat
* **Mixture-of-Agents (MoA)** — layered aggregator stack
* **Blackboard** — shared scratchpad with opportunistic agents
* **Auction** — capability-bidding for best agent per sub-task

Every pattern shares the same entry signature
``async def run(task: str, agents: Dict[str, Any]) -> dict``
so they can be A/B-tested against the built-in orchestrator.
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/orchestrator_patterns.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio          # used for parallel gather in MoA
import logging
import uuid
from collections import defaultdict
from typing import Any, Awaitable, Callable, Dict, List, Optional

log = logging.getLogger("alt.orchestrator")


# ============================================================================
# 1. SWARM (OpenAI-style)
#    Agents *handoff* the conversation to each other dynamically.
#    A handoff is itself an LLM-driven decision, but here we approximate
#    it with a deterministic router.
# ============================================================================
# Purpose: Define the class `SwarmOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SwarmOrchestrator:
    """OpenAI Swarm-style orchestrator.

    Each agent, given the current conversation, decides whether to
    ``answer`` or ``handoff`` to another named agent. The router keeps
    control until an agent produces a terminal ``answer``.
    """

    def __init__(self, max_handoffs: int = 4):
        self.max_handoffs = max_handoffs                  # prevent infinite handoffs

    async def run(self, task: str, agents: Dict[str, Any]) -> Dict[str, Any]:
        """Drive the conversation; one agent at a time, with optional handoff."""
        current_name, history = next(iter(agents.items())), [task]   # seed with first agent
        transcript: List[str] = []                        # trace for XAI
        for i in range(self.max_handoffs + 1):
            agent = agents[current_name]
            # Each agent exposes `.respond(history) -> {"reply": ..., "handoff": "?"}`
            try:
                response = await agent.respond(history) if _is_async(agent.respond) \
                           else agent.respond(history)
            except Exception as e:
                return {"error": str(e), "transcript": transcript, "strategy": "swarm"}
            transcript.append(f"[{current_name}] {str(response)[:300]}")
            # Handoff or terminal answer?
            handoff = response.get("handoff") if isinstance(response, dict) else None
            if handoff and handoff in agents and i < self.max_handoffs:
                history.append(str(response.get("reply", "")))
                current_name = handoff
                continue
            # terminal answer
            return {
                "task": task, "agent": current_name,
                "transcript": transcript,
                "answer": response.get("reply") if isinstance(response, dict) else response,
                "handoffs": i, "strategy": "swarm",
                "trace_id": f"swrm_{uuid.uuid4().hex[:10]}",
            }
        # Safety fallback after max_handoffs
        return {"task": task, "transcript": transcript, "handoffs": self.max_handoffs,
                "answer": "(max handoffs reached)", "strategy": "swarm_max"}


# ============================================================================
# 2. GROUP CHAT (AutoGen-style)
#    Manager selects the next speaker — typically via an LLM "selector"
#    that sees the transcript and picks the most-relevant agent.
# ============================================================================
# Purpose: Define the class `GroupChatOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GroupChatOrchestrator:
    """AutoGen-style ``GroupChatManager``.

    Speaker selection is approximated by scoring each agent against the
    most-recent message using a cheap keyword-overlap metric.
    """

    def __init__(self, max_rounds: int = 6):
        self.max_rounds = max_rounds

    async def run(self, task: str, agents: Dict[str, Any], selector=None) -> Dict[str, Any]:
        """Drive the chat, selecting the next agent each round."""
        transcript: List[Dict[str, str]] = [{"name": "user", "content": task}]
        for r in range(self.max_rounds):
            speaker = self._select_speaker(transcript, agents, selector)
            last = transcript[-1]["content"]              # most recent message
            agent = agents[speaker]
            try:
                resp = await agent.respond([m["content"] for m in transcript]) \
                       if _is_async(agent.respond) else agent.respond(transcript)
            except Exception as e:
                transcript.append({"name": speaker, "content": f"err:{e}"})
                continue
            content = resp.get("reply") if isinstance(resp, dict) else str(resp)
            transcript.append({"name": speaker, "content": str(content)[:600]})
        # Synthesise a final answer from the whole transcript (last message wins).
        return {
            "task": task, "transcript": transcript, "rounds": self.max_rounds,
            "answer": transcript[-1]["content"], "strategy": "group_chat",
            "trace_id": f"gc_{uuid.uuid4().hex[:10]}",
        }

    @staticmethod
    def _select_speaker(transcript: List[Dict[str, str]],
                        agents: Dict[str, Any], selector=None) -> str:
        """Pick the next speaker — call user's selector, or fall back to overlap scoring."""
        if callable(selector):                            # user-provided selector (often LLM)
            try:
                pick = selector(transcript)
                if pick in agents:                        # validate pick
                    return pick
            except Exception:
                log.debug("[GroupChat] selector failed; using overlap fallback")
        last = transcript[-1]["content"].lower()         # most recent message
        best, best_score = next(iter(agents.keys())), -1  # default first agent
        for name, agent in agents.items():
            # Score: count of name-token hits in the last message.
            score = last.count(name.lower())
            if callable(getattr(agent, "score_topic", None)):
                try:
                    score += agent.score_topic(last)
                except Exception:
                    pass
            if score > best_score:
                best, best_score = name, score
        return best


# ============================================================================
# 3. MIXTURE-OF-AGENTS (MoA)
#    Layered architecture: each layer aggregates outputs from the previous
#    layer through multiple LLM calls — Wang+'24.
# ============================================================================
# Purpose: Define the class `MixtureOfAgentsOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MixtureOfAgentsOrchestrator:
    """Mixture-of-Agents — layered aggregator stack.

    Each **layer** contains `n_agents` workers; their outputs are
    concatenated and passed to the next layer's aggregator. After
    `n_layers` of refinement, a final aggregator produces the answer.
    """

    def __init__(self, n_layers: int = 3, n_agents_per_layer: int = 3):
        self.n_layers = n_layers
        self.k = n_agents_per_layer

    async def run(self, task: str, agents: Dict[str, Any]) -> Dict[str, Any]:
        """Run all workers in each layer concurrently; aggregate per layer."""
        layer_outputs: List[List[str]] = []
        for layer in range(self.n_layers):
            layer_in = task if layer == 0 else "\n".join(layer_outputs[-1])  # cascade input
            sampled = self._sample_agents(agents, self.k)
            coros = [self._call(a, layer_in) for a in sampled]              # one per worker
            outputs = await asyncio.gather(*coros, return_exceptions=False)  # parallel
            layer_outputs.append([str(o)[:600] for o in outputs])           # record
        # Final aggregation — concatenate last layer's outputs and synthesise
        final_input = "\n".join(layer_outputs[-1])
        synth = await self._synthesise(task, final_input, agents)
        return {
            "task": task, "layers": len(layer_outputs), "k": self.k,
            "layer_outputs": layer_outputs, "answer": synth,
            "strategy": "mixture_of_agents",
            "trace_id": f"moa_{uuid.uuid4().hex[:10]}",
        }

    async def _call(self, agent: Any, prompt: str) -> str:
        """Call a single agent defensively."""
        try:
            r = await agent.respond([prompt]) if _is_async(agent.respond) else agent.respond([prompt])
            return r.get("reply") if isinstance(r, dict) else str(r)
        except Exception as e:
            return f"err:{e}"

    async def _synthesise(self, task: str, ctx: str, agents: Dict[str, Any]) -> str:
        """Pick any agent as a 'synthesiser' (the first), feed it the cascade."""
        synth = next(iter(agents.values())) if agents else None
        if synth is None:
            return ctx[:1200]
        try:
            r = await synth.respond([f"Task: {task}", f"Summarise these candidates:\n{ctx}"]) \
                   if _is_async(synth.respond) else synth.respond([task, ctx])
            return r.get("reply") if isinstance(r, dict) else str(r)
        except Exception:
            return ctx[:1200]

    @staticmethod
    def _sample_agents(agents: Dict[str, Any], k: int) -> List[Any]:
        """Take up to k agents; round-robin is fine for a small registry."""
        if len(agents) <= k:
            return list(agents.values())
        # deterministic round-robin so traces are reproducible
        keys = list(agents.keys())
        step = max(1, len(keys) // k)
        return [agents[keys[(i * step) % len(keys)]] for i in range(k)]


# ============================================================================
# 4. BLACKBOARD
#    Shared scratchpad read & written by opportunistic agents.
# ============================================================================
# Purpose: Define the class `BlackboardOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class BlackboardOrchestrator:
    """Blackboard pattern — shared scratchpad + opportunistic agents.

    Each agent polls the blackboard and writes its contribution when it
    can advance the state. Control returns to the manager between polls.
    """

    def __init__(self, max_ticks: int = 8):
        self.max_ticks = max_ticks

    async def run(self, task: str, agents: Dict[str, Any]) -> Dict[str, Any]:
        blackboard: Dict[str, Any] = {"task": task, "facts": [], "hypotheses": []}
        trace: List[Dict[str, Any]] = []
        for tick in range(self.max_ticks):
            progress_this_tick = False
            for name, agent in agents.items():
                try:
                    contribution = await agent.opportunistic_read(blackboard) \
                                   if _is_async(agent.opportunistic_read) \
                                   else agent.opportunistic_read(blackboard)
                except Exception:
                    continue
                if not contribution:                       # agent declined to contribute
                    continue
                self._write(blackboard, contribution)       # apply contribution
                trace.append({"tick": tick, "agent": name, "contribution": str(contribution)[:200]})
                progress_this_tick = True
            if not progress_this_tick:
                break                                       # converged (no one wrote this tick)
        return {
            "task": task, "blackboard": blackboard, "trace": trace,
            "answer": blackboard.get("answer") or " | ".join(str(f) for f in blackboard["facts"]),
            "strategy": "blackboard",
            "trace_id": f"bb_{uuid.uuid4().hex[:10]}",
        }

    @staticmethod
    def _write(board: Dict[str, Any], contribution: Dict[str, Any]) -> None:
        """Merge the agent's contribution into the appropriate blackboard slot."""
        kind = contribution.get("kind", "facts")           # default: facts slot
        if kind not in board:                              # lazily extend board
            board[kind] = []
        board[kind].append(contribution.get("value", contribution))


# ============================================================================
# 5. AUCTION
#    Each agent *bids* a confidence score per sub-task; the orchestrator
#    routes each sub-task to the highest-bidding agent.
# ============================================================================
# Purpose: Define the class `AuctionOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AuctionOrchestrator:
    """Auction-based dispatcher.

    The user supplies a ``task_decomposer`` that splits the objective
    into sub-tasks; for each sub-task each agent returns a bid score;
    the highest-bidding agent executes it.
    """

    def __init__(self, task_decomposer=None):
        # default = single sub-task = the whole objective
        self.task_decomposer = task_decomposer or (lambda t: [(t, {})])

    async def run(self, task: str, agents: Dict[str, Any]) -> Dict[str, Any]:
        sub_tasks = self.task_decomposer(task)             # [(sub_task, kwargs), ...]
        results: List[Dict[str, Any]] = []
        for sub_task, kwargs in sub_tasks:
            bids = await self._collect_bids(sub_task, agents)
            winner, winning_bid = max(bids.items(), key=lambda kv: kv[1]) if bids else (None, 0.0)
            if winner is None:
                results.append({"task": sub_task, "winner": None, "output": "no-bidders"})
                continue
            out = await self._execute(agents[winner], sub_task, kwargs)
            results.append({"task": sub_task, "winner": winner, "bid": winning_bid, "output": out})
        return {
            "task": task, "sub_tasks": results,
            "answer": " | ".join(r["output"][:200] for r in results),
            "strategy": "auction",
            "trace_id": f"auc_{uuid.uuid4().hex[:10]}",
        }

    async def _collect_bids(self, sub_task: str, agents: Dict[str, Any]) -> Dict[str, float]:
        """Each agent returns a confidence float; we collect them as a dict."""
        bids: Dict[str, float] = {}
        for name, agent in agents.items():
            try:
                bid = await agent.bid(sub_task) if _is_async(agent.bid) else agent.bid(sub_task)
                bids[name] = float(bid)
            except Exception:
                bids[name] = 0.0
        return bids

    @staticmethod
    async def _execute(agent: Any, sub_task: str, kwargs: Dict[str, Any]) -> str:
        """The winning agent executes its sub-task — duck-typed `.execute`."""
        try:
            r = await agent.execute(sub_task, **kwargs) if _is_async(agent.execute) \
                else agent.execute(sub_task, **kwargs)
            return r.get("reply") if isinstance(r, dict) else str(r)
        except Exception as e:
            return f"err:{e}"


# ─── shared helper ────────────────────────────────────────────────────────
import inspect
# Purpose: Define the function `_is_async` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _is_async(fn: Callable) -> bool:
    """Detect coroutine functions so we can `await` correctly."""
    return inspect.iscoroutinefunction(fn)
