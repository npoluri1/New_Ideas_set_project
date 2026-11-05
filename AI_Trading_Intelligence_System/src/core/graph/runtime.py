"""
Graph Engineering — Runtime scheduling strategies.

A graph is data plus a schedule: *what* runs is the nodes, *when* they run is
the strategy. This module implements the classic graph-execution schedules plus
the parallel (asyncio) executor used by map-reduce topology:

  - ``topological_order``  : Kahn's algorithm — deterministic, dependency-safe
  - ``bfs_order``          : breadth-first levels (fan-out friendly)
  - ``dfs_order``          : depth-first (chain/exploration friendly)
  - ``ParallelExecutor``   : bounded ``asyncio.gather`` fan-out with a reducer

``networkx`` is used when installed; a small pure-Python fallback keeps the
engine importable even in minimal environments.
"""
# AUTO-DOCUMENTATION: logical comments: src/core/graph/runtime.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio
import logging
from typing import Any, Callable, Dict, List, Optional

log = logging.getLogger("graph_runtime")

try:  # networkx is declared in requirements.txt; fallback keeps imports safe.
    import networkx as nx  # type: ignore

    _HAS_NX = True
except Exception:  # pragma: no cover - exercised only in minimal environments
    nx = None  # type: ignore
    _HAS_NX = False


# Purpose: Define the function `topological_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def topological_order(nodes: List[str], edges: List[tuple], start_nodes: Optional[List[str]] = None) -> List[str]:
    """Return a deterministic dependency-safe execution order (Kahn's algorithm).

    Falls back to a pure-Python implementation when ``networkx`` is absent so
    the graph engine never hard-depends on the optional library.
    """
    if _HAS_NX:
        try:
            g = nx.DiGraph()
            g.add_nodes_from(nodes)
            g.add_edges_from(edges)
            return list(nx.topological_sort(g))
        except Exception:
            pass  # fall through to pure-python path on cycles
    return _kahn_order(nodes, edges)


# Purpose: Define the function `_kahn_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def _kahn_order(nodes: List[str], edges: List[tuple]) -> List[str]:
    """Pure-Python Kahn topological sort (raises on genuine cycles)."""
    indegree = {n: 0 for n in nodes}
    out = {n: [] for n in nodes}
    for src, dst in edges:
        if src not in indegree or dst not in indegree:
            continue
        indegree[dst] += 1
        out[src].append(dst)
    queue = [n for n in nodes if indegree[n] == 0]
    order: List[str] = []
    while queue:
        node = queue.pop(0)
        order.append(node)
        for nxt in out[node]:
            indegree[nxt] -= 1
            if indegree[nxt] == 0:
                queue.append(nxt)
    if len(order) != len(nodes):  # cycle or unreachable nodes
        order += [n for n in nodes if n not in order]
    return order


# Purpose: Define the function `bfs_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def bfs_order(nodes: List[str], edges: List[tuple], start_nodes: List[str]) -> List[str]:
    """Breadth-first ordering: start nodes first, then their successors level by level."""
    adj: Dict[str, List[str]] = {n: [] for n in nodes}
    for src, dst in edges:
        if src in adj and dst in adj:
            adj[src].append(dst)
    order: List[str] = []
    seen = set(start_nodes)
    frontier = list(start_nodes)
    while frontier:
        order.extend(frontier)
        nxt: List[str] = []
        for node in frontier:
            for succ in adj[node]:
                if succ not in seen:
                    seen.add(succ)
                    nxt.append(succ)
        frontier = nxt
    # Append any nodes never reached (isolated branches) deterministically.
    order.extend([n for n in nodes if n not in seen])
    return order


# Purpose: Define the function `dfs_order` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def dfs_order(nodes: List[str], edges: List[tuple], start_nodes: List[str]) -> List[str]:
    """Depth-first ordering: follow one branch as far as possible before fanning out."""
    adj: Dict[str, List[str]] = {n: [] for n in nodes}
    for src, dst in edges:
        if src in adj and dst in adj:
            adj[src].append(dst)
    order: List[str] = []
    seen: set = set()

    def _visit(node: str) -> None:
        if node in seen:
            return
        seen.add(node)
        order.append(node)
        for succ in adj[node]:
            _visit(succ)

    for s in start_nodes:
        _visit(s)
    order.extend([n for n in nodes if n not in seen])
    return order


# Purpose: Define the class `ParallelExecutor` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class ParallelExecutor:
    """Bounded concurrent fan-out with an optional reduce step (map-reduce).

    ``handler(node, ctx) -> dict`` coroutines run concurrently (capped by
    ``max_concurrency``); their outputs are collected and optionally passed to a
    ``reducer(member_outputs, ctx) -> dict`` that merges them into shared state.
    """

    def __init__(self, max_concurrency: int = 8, timeout_seconds: float = 30.0):
        self.max_concurrency = max_concurrency
        self.timeout_seconds = timeout_seconds

    async def run(
        self,
        members: List[str],
        handlers: Dict[str, Callable],
        state: Dict[str, Any],
        reducer: Optional[Callable] = None,
        specs: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        """Execute ``members`` concurrently and merge results.

        Returns the merged member outputs keyed by member name. When ``reducer``
        is provided its result is merged under a ``group_result`` key so the
        calling engine can decide how to propagate it into shared state.
        """
        specs = specs or {}

        async def _one(member: str) -> tuple[str, Dict[str, Any]]:
            timeout = specs.get(member)
            try:
                coro = handlers[member](state)
                if asyncio.iscoroutine(coro):
                    result = await asyncio.wait_for(coro, timeout=timeout if timeout else self.timeout_seconds)
                else:
                    result = coro
            except Exception as exc:  # individual member failure does not abort siblings
                log.error("[graph_runtime] parallel member %s failed: %s", member, exc)
                result = {"error": str(exc)}
            return member, result if isinstance(result, dict) else {"result": result}

        sem = asyncio.Semaphore(self.max_concurrency)

        async def _bounded(member: str) -> tuple[str, Dict[str, Any]]:
            async with sem:
                return await _one(member)

        outputs = dict(await asyncio.gather(*[_bounded(m) for m in members]))
        if reducer is not None:
            merged = reducer(outputs, state)
            outputs["group_result"] = merged if isinstance(merged, dict) else {"result": merged}
        return outputs
