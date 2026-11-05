"""Tests — Graph Engineering (src/core/graph/: universal engine + 10 topologies)."""
# AUTO-DOCUMENTATION: logical comments: tests/test_graph_engineering.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import asyncio
import pytest

from src.core.graph import presets, factory
from src.core.graph.engine import GraphEngine
from src.core.graph.models import (
    GraphBudget, GraphDefinition, GraphNodeSpec, GraphEdgeSpec, GraphTopology,
)
from src.core.graph.visualization import to_mermaid, to_ascii, to_json_schema


def _run(coro):
    """Run a coroutine without breaking the main-thread event loop.

    ``asyncio.run`` leaves no current loop on Python 3.11, which breaks later
    tests that call ``asyncio.get_event_loop()``; a fresh loop is left in place.
    """
    loop = asyncio.new_event_loop()
    try:
        return loop.run_until_complete(coro)
    finally:
        loop.close()
        asyncio.set_event_loop(asyncio.new_event_loop())


# ─── Preset catalogue ──────────────────────────────────────────────────────

# Purpose: Define the class `TestPresetCatalogue` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestPresetCatalogue:
    def test_all_presets_execute(self):
        for name in presets.PRESET_NAMES:
            definition, handlers = presets.get_preset(name)
            assert definition.nodes, f"preset {name} has no nodes"
            assert handlers, f"preset {name} has no handlers"
            engine = GraphEngine(budget=GraphBudget())
            for key, handler in handlers.items():
                engine.register_handler(key, handler)
            run = _run(engine.run_definition(definition))
            assert run.status in ("completed", "budget_exceeded"), (
                f"preset {name} failed: {run.reason}"
            )

    def test_list_presets_shape(self):
        items = presets.list_presets()
        assert {p["name"] for p in items} == set(presets.PRESET_NAMES)
        assert all("description" in p for p in items)


# ─── Topology catalogue ────────────────────────────────────────────────────

# Purpose: Define the class `TestTopologies` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestTopologies:
    def test_topology_enum(self):
        values = [t.value for t in GraphTopology]
        assert values == ["chain", "dag", "cyclic", "conditional", "parallel",
                          "supervisor", "state_machine", "streaming", "consensus", "retry"]

    def test_detect_topology_precedence(self):
        assert factory.detect_topology([], []) is GraphTopology.DAG
        assert factory.detect_topology(["a", "b"], [("a", "b")]) is GraphTopology.CHAIN
        assert factory.detect_topology(["a", "b", "c"], [("a", "b"), ("a", "c")]) is GraphTopology.DAG
        assert factory.detect_topology(["a", "b"], [("a", "b"), ("b", "a")]) is GraphTopology.CYCLIC
        assert factory.detect_topology(["a", "b"], [("a", "b")], conditions={("a", "b"): lambda r: True}) is GraphTopology.CONDITIONAL
        assert factory.detect_topology(["a", "b", "c"], [("a", "b"), ("a", "c")], parallel_groups={"g": ["b", "c"]}) is GraphTopology.PARALLEL
        assert factory.detect_topology(["a"], [], subgraphs={"a": None}) is GraphTopology.SUPERVISOR
        assert factory.detect_topology(["a"], [], transitions={"a": {"go": "a"}}) is GraphTopology.STATE_MACHINE


# ─── Universal engine execution ────────────────────────────────────────────

def _chain_engine():
    """chain: a -> b -> c with a reducer-ish final node."""
    engine = GraphEngine(budget=GraphBudget())
    engine.register_handler("a", lambda ctx: {"a_out": int(ctx.get("seed", 0)) + 1})
    engine.register_handler("b", lambda ctx: {"b_out": ctx["a_out"] * 2})
    engine.register_handler("c", lambda ctx: {"c_out": ctx["b_out"] + 1})
    engine.load_definition(GraphDefinition(
        name="chain",
        nodes=[GraphNodeSpec(name="a"), GraphNodeSpec(name="b"), GraphNodeSpec(name="c")],
        edges=[GraphEdgeSpec(source="a", target="b"), GraphEdgeSpec(source="b", target="c")],
        start_nodes=["a"],
    ))
    return engine


# Purpose: Define the class `TestEngineExecution` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestEngineExecution:
    def test_chain_run(self):
        run = _run(_chain_engine().run("chain_run", ["a"], {"seed": 10}))
        assert run.status == "completed"
        assert run.nodes_executed == ["a", "b", "c"]
        assert run.checkpoint["c_out"] == ((10 + 1) * 2) + 1
        assert len(run.trace) == 3

    def test_unknown_start_node_fails_cleanly(self):
        engine = _chain_engine()
        run = _run(engine.run("chain_run", ["missing"]))
        assert run.status == "failed"
        assert "missing" in run.reason

    def test_node_budget_exceeded(self):
        engine = GraphEngine(budget=GraphBudget(max_nodes=2))
        engine.register_handler("x", lambda ctx: {"y": 1})
        engine.load_definition(GraphDefinition(
            name="loop",
            nodes=[GraphNodeSpec(name="x")],
            edges=[GraphEdgeSpec(source="x", target="x")],
            start_nodes=["x"],
        ))
        run = _run(engine.run("loop_run", ["x"]))
        assert run.status == "budget_exceeded"

    def test_build_graph_from_dict(self):
        definition_dict = {
            "name": "mini",
            "nodes": [{"name": "a"}, {"name": "b"}],
            "edges": [{"source": "a", "target": "b"}],
            "start_nodes": ["a"],
        }
        engine = factory.build_graph(definition_dict, handlers={
            "a": lambda ctx: {"a_out": 1},
            "b": lambda ctx: {"b_out": ctx["a_out"] + 1},
        })
        run = _run(engine.run("mini_run", ["a"]))
        assert run.status == "completed"
        assert run.checkpoint["b_out"] == 2

    def test_build_graph_from_preset(self):
        engine = factory.build_graph("consensus_graph")
        definition, _ = presets.get_preset("consensus_graph")
        run = _run(engine.run("preset_run", definition.start_nodes,
                              {"signals": ["BUY", "SELL", "BUY"]}))
        assert run.status == "completed"
        assert run.checkpoint["consensus"] == "BUY"


# ─── Conditional, parallel, state-machine ──────────────────────────────────

def _conditional_engine():
    engine = GraphEngine(budget=GraphBudget())
    engine.register_handler("validate", lambda ctx: {"ok": ctx.get("flag", False)})
    engine.register_handler("approve", lambda ctx: {"verdict": "APPROVED"})
    engine.register_handler("reject", lambda ctx: {"verdict": "REJECTED"})
    engine.add_node(GraphNodeSpec(name="validate"))
    engine.add_node(GraphNodeSpec(name="approve"))
    engine.add_node(GraphNodeSpec(name="reject"))
    engine.add_conditional_edge("validate", "approve", lambda r: r.get("ok"))
    engine.add_conditional_edge("validate", "reject", lambda r: not r.get("ok"))
    return engine


# Purpose: Define the class `TestRoutingTopologies` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestRoutingTopologies:
    def test_conditional_routes_to_approve(self):
        run = _run(_conditional_engine().run("c1", ["validate"], {"flag": True}))
        assert run.status == "completed"
        assert run.checkpoint["verdict"] == "APPROVED"

    def test_conditional_routes_to_reject(self):
        run = _run(_conditional_engine().run("c2", ["validate"], {"flag": False}))
        assert run.status == "completed"
        assert run.checkpoint["verdict"] == "REJECTED"

    def test_state_machine_transitions(self):
        engine = GraphEngine(budget=GraphBudget())
        engine.register_handler("idle", lambda ctx: {"event": "start"})
        engine.register_handler("run", lambda ctx: {"event": "done"})
        engine.add_node(GraphNodeSpec(name="idle"))
        engine.add_node(GraphNodeSpec(name="run"))
        engine.add_transition("idle", "start", "run")
        run = _run(engine.run("sm", ["idle"]))
        assert run.status == "completed"
        assert run.nodes_executed == ["idle", "run"]

    def test_parallel_group_reducer(self):
        engine = GraphEngine(budget=GraphBudget())
        engine.register_handler("ingest", lambda ctx: {"rows": 100})
        engine.register_handler("w1", lambda ctx: {"part": ctx["rows"] // 3})
        engine.register_handler("w2", lambda ctx: {"part": ctx["rows"] // 3})
        engine.register_handler("w3", lambda ctx: {"part": ctx["rows"] - 2 * (ctx["rows"] // 3)})
        engine.register_handler("merge", lambda ctx: {"merged": ctx["w1"]["part"] + ctx["w2"]["part"] + ctx["w3"]["part"]})
        engine.add_node(GraphNodeSpec(name="ingest"))
        engine.add_node(GraphNodeSpec(name="w1"))
        engine.add_node(GraphNodeSpec(name="w2"))
        engine.add_node(GraphNodeSpec(name="w3"))
        engine.add_node(GraphNodeSpec(name="merge"))
        engine.add_edge("ingest", "w1")
        engine.add_edge("ingest", "w2")
        engine.add_edge("ingest", "w3")
        engine.add_edge("w1", "merge")
        engine.add_edge("w2", "merge")
        engine.add_edge("w3", "merge")
        engine.add_parallel_group("workers", ["w1", "w2", "w3"], reducer=lambda outputs, state: state)
        run = _run(engine.run("par", ["ingest"], topology=GraphTopology.PARALLEL))
        assert run.status == "completed"
        assert run.checkpoint.get("merged", 0) == 100


# ─── Human-in-the-loop, budgets, resilience ────────────────────────────────

# Purpose: Define the class `TestGovernance` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestGovernance:
    def test_hitl_approval_flow(self):
        engine = GraphEngine(budget=GraphBudget())
        engine.register_handler("gate", lambda ctx: {"released": True}, spec=GraphNodeSpec(name="gate", requires_human_approval=True))
        engine.register_handler("done", lambda ctx: {"done": ctx.get("released")})
        engine.add_node(GraphNodeSpec(name="gate", requires_human_approval=True))
        engine.add_node(GraphNodeSpec(name="done"))
        engine.add_edge("gate", "done")
        run = _run(engine.run("hitl_graph", ["gate"]))
        assert run.status == "awaiting_approval"
        assert run.current_node == "gate"
        resumed = engine.approve_node(run.run_id, "gate")
        assert resumed.status == "running"
        finished = _run(engine.resume(run.run_id))
        assert finished.status == "completed"
        assert finished.checkpoint["done"] is True

    def test_kill_switch_aborts(self):
        engine = GraphEngine(budget=GraphBudget())
        engine.register_handler("a", lambda ctx: {"v": 1})
        engine.register_handler("b", lambda ctx: {"v": 2})
        engine.add_node(GraphNodeSpec(name="a"))
        engine.add_node(GraphNodeSpec(name="b"))
        engine.add_edge("a", "b")
        engine.set_kill_switch(lambda: True)
        run = _run(engine.run("ks", ["a"]))
        assert run.status == "aborted"

    def test_run_stats(self):
        engine = _chain_engine()
        _run(engine.run("stats_run", ["a"], {"seed": 1}))
        stats = engine.stats()
        assert stats["runs"] == 1
        assert stats["nodes"] == 3


# ─── Visualization ─────────────────────────────────────────────────────────

# Purpose: Define the class `TestVisualization` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class TestVisualization:
    def test_mermaid_contains_nodes(self):
        definition, _ = presets.get_preset("consensus_graph")
        diagram = to_mermaid(definition)
        assert "voter_a" in diagram
        assert "aggregate" in diagram
        assert "mermaid" in diagram.lower()

    def test_ascii_render(self):
        definition, _ = presets.get_preset("trading_analysis_graph")
        diagram = to_ascii(definition)
        assert "fetch" in diagram
        assert "decide" in diagram

    def test_json_schema(self):
        definition, _ = presets.get_preset("rag_query_graph")
        schema = to_json_schema(definition)
        assert schema["name"] == "rag_query_graph"
        assert schema["nodes"]
