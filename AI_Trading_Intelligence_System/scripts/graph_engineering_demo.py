#!/usr/bin/env python3
"""
Graph Engineering Demo — end-to-end walkthrough of the AI graph catalogue.

Runs several production presets through the universal ``GraphEngine`` and prints
their execution traces plus generated design diagrams. Everything here is local
and deterministic (no network, no LLM), so it doubles as a smoke test.
"""
# AUTO-DOCUMENTATION: logical comments: scripts/graph_engineering_demo.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations

import asyncio
import sys
from pathlib import Path
from typing import Any, Dict

REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

from src.core.graph import presets
from src.core.graph.engine import GraphEngine
from src.core.graph.models import GraphBudget, GraphDefinition, GraphTopology
from src.core.graph.visualization import to_ascii, to_mermaid


def _make_engine() -> GraphEngine:
    """Build a budget-guarded engine shared by all demo runs."""
    return GraphEngine(budget=GraphBudget(max_nodes=64, max_cycles=5))


def _load(engine: GraphEngine, preset: str) -> GraphDefinition:
    """Register handlers and load the graph definition for a preset."""
    definition, handlers = presets.get_preset(preset)
    for key, handler in handlers.items():
        engine.register_handler(key, handler)
    engine.load_definition(definition)
    return definition


async def demo_chain() -> None:
    print("\n[1] CHAIN  — trading_analysis_graph (fetch -> indicators -> signal -> risk -> decide)")
    engine = _make_engine()
    definition = _load(engine, "trading_analysis_graph")
    run = await engine.run(
        "trading_demo",
        start_nodes=definition.start_nodes,
        initial_state={"symbol": "AAPL"},
        topology=GraphTopology.CHAIN,
    )
    print(f"    status={run.status}  nodes={run.nodes_executed}")
    print(f"    final signal={run.checkpoint.get('decision')}  risk={run.checkpoint.get('risk_level')}")


async def demo_parallel() -> None:
    print("\n[2] PARALLEL  — data_analysis_graph (ingest -> transform -> 3 parallel workers -> merge)")
    engine = _make_engine()
    definition = _load(engine, "data_analysis_graph")
    run = await engine.run("data_demo", start_nodes=definition.start_nodes, initial_state={"rows": 100})
    print(f"    status={run.status}  nodes={run.nodes_executed}")
    print(f"    merged_rows={run.checkpoint.get('merged_rows')}  stats={run.checkpoint.get('stats')}")


async def demo_consensus() -> None:
    print("\n[3] CONSENSUS  — consensus_graph (3 voters -> aggregate)")
    engine = _make_engine()
    definition = _load(engine, "consensus_graph")
    run = await engine.run("consensus_demo", start_nodes=definition.start_nodes, initial_state={"signals": ["BUY", "SELL", "BUY"]})
    print(f"    status={run.status}  nodes={run.nodes_executed}")
    print(f"    consensus={run.checkpoint.get('consensus')}  tally={run.checkpoint.get('tally')}")


async def demo_visualization() -> None:
    print("\n[4] VISUALIZATION  — consensus_graph ascii + mermaid")
    definition, _ = presets.get_preset("consensus_graph")
    print(to_ascii(definition))
    print("    mermaid:")
    for line in to_mermaid(definition).splitlines()[:8]:
        print(f"      {line}")


async def main() -> None:
    print("=" * 72)
    print("AI GRAPH ENGINEERING DEMO — 10 topologies / 11 presets / universal engine")
    print("=" * 72)
    print(f"topologies: {[t.value for t in GraphTopology]}")
    print("presets:")
    for p in presets.list_presets():
        print(f"    - {p['name']}: {p['description']}")

    await demo_chain()
    await demo_parallel()
    await demo_consensus()
    await demo_visualization()

    print("\n" + "=" * 72)
    print("All demo presets completed successfully.")
    print("=" * 72)


if __name__ == "__main__":
    asyncio.run(main())
