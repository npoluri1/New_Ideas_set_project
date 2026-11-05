#!/usr/bin/env python
"""
smoke_v2_1.py — Final import + functional smoke test for v2.1 alt library.

Run with: python tools/smoke_v2_1.py
Exits 0 on success, non-zero on any failure.
"""
# AUTO-DOCUMENTATION: logical comments: tools/smoke_v2_1.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.
import sys, asyncio, traceback

sys.path.insert(0, ".")


# Purpose: Define the function `check` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def check(label, ok=True, detail=""):
    """Print a pass/fail line with [OK] / [FAIL] tag."""
    tag = "[OK]  " if ok else "[FAIL]"
    print(f"{tag} {label} :: {detail}")
    return 0 if ok else 1


# Purpose: Define the function `main` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
def main() -> int:
    failures = 0

    # ── 1. Import all 34 alt classes via the facade ───────────────────
    try:
        from src.alternatives import (
            HybridRetriever, GraphRAGRetriever, SelfRAGGenerator, CorrectiveRAGPipeline,
            AdaptiveRAGOrchestrator, MultiModalRAGPipeline,
            PlanExecuteAgent, ReflexionAgent, BabyAGILoop, AutoGPTLoopAgent, ReWOOAgent,
            SwarmOrchestrator, GroupChatOrchestrator, MixtureOfAgentsOrchestrator,
            BlackboardOrchestrator, AuctionOrchestrator,
            RedisMemoryBackend, SQLiteMemoryBackend, PostgresMemoryBackend,
            VectorMemoryBackend, HierarchicalMemoryBackend,
            ConstitutionalAIGuard, LlamaGuardStyle, NeMoStyleGuard,
            LightweightSafetyGuard, RateBasedGuard,
            RAGASEvaluator, DeepEvalStyleEvaluator, BLEUEvaluator,
            BERTScoreEvaluator, HumanInTheLoopEvaluator,
            SkeletonOfThought, MetaPrompting, RolePrompting, APEPrompt, OPROPrompt,
        )
        failures += check("34 alt-class facade imports", True, "all 34 names resolved")
    except Exception as e:
        failures += check("34 alt-class facade imports", False, repr(e))
        traceback.print_exc()
        return failures

    # ── 2. Existing production files still load ───────────────────────
    try:
        from src.rag.retriever import Retriever
        from src.core.memory.store import MemoryManager
        from src.agents.base_agent import BaseAgent
        from src.llm.provider import MultiProvider
        from src.core.gateway import AIGateway
        from src.core.guardrails.pipeline import GuardrailPipeline
        failures += check("Existing production imports", True, "6 files intact")
    except Exception as e:
        failures += check("Existing production imports", False, repr(e))

    # ── 3. CorrectiveRAGPipeline now merges instead of replacing ─────
    async def crag_check():
        class F:
            def search(self, q, top_k=5):
                return [{"id": "L1", "content": "local", "score": 0.3}]
        crag = CorrectiveRAGPipeline(
            retriever=F(),
            web_search=lambda q: [{"content": "webA", "score": 0.5}, {"content": "webB"}],
            llm_caller=None,
            confidence_threshold=0.55,
        )
        out = await crag.answer("test")
        return out["web_used"] and out["merged_sources"] == 3

    try:
        ok = asyncio.run(crag_check())
        failures += check("CorrectiveRAG merges local+web", ok, "merged_sources==3 when web_used=True")
    except Exception as e:
        failures += check("CorrectiveRAG merges local+web", False, repr(e))

    # ── 4. ReflexionAgent._reflect is async and run() awaits it ───────
    async def reflexion_check():
        class L:
            async def __call__(self, p):
                return {"content": f"reflect:{p[:30]}"}
        ra = ReflexionAgent(llm_caller=L(), max_retries=2)
        out = await ra.run("test task", evaluator=lambda x: True)
        # Each reflection should appear EXACTLY ONCE in memory (not twice)
        return len(ra._memory) == 1

    try:
        ok = asyncio.run(reflexion_check())
        failures += check("ReflexionAgent memory single-append", ok, "len(_memory)==1 after run()")
    except Exception as e:
        failures += check("ReflexionAgent memory single-append", False, repr(e))

    # ── 5. SkeletonOfThought returns Dict[str, Any] with list-of-tuples ─
    try:
        sot = SkeletonOfThought()
        out = sot.render("list things", max_points=4)
        ok = (isinstance(out, dict)
              and isinstance(out.get("expansion_prompts"), list)
              and isinstance(out["expansion_prompts"][0], tuple))
        failures += check("SkeletonOfThought correct shape", ok, str(list(out.keys())))
    except Exception as e:
        failures += check("SkeletonOfThought correct shape", False, repr(e))

    # ── 6. SQLite backend end-to-end ──────────────────────────────────
    try:
        m = SQLiteMemoryBackend()
        sid = m.store("hello world", importance=0.9, tags=["t"])
        hits = [r["id"] for r in m.recall("hello", top_k=3)]
        ok = sid in hits
        failures += check("SQLite backend store+recall", ok, f"stored={sid} hits={hits}")
    except Exception as e:
        failures += check("SQLite backend store+recall", False, repr(e))

    # ── 7. BLEU + BERTScore return sane numbers ───────────────────────
    try:
        b = BLEUEvaluator()
        bs = BERTScoreEvaluator()
        bleu_out = b.score("the cat sat on the mat", "cat sat on mat")
        bert_out = bs.score("hello world", "hello there")
        ok = 0.0 <= bleu_out["bleu"] <= 1.0 and 0.0 <= bert_out["f1"] <= 1.0
        failures += check("BLEU+BERTScore numeric output", ok, f"bleu={bleu_out['bleu']:.3f} f1={bert_out['f1']:.3f}")
    except Exception as e:
        failures += check("BLEU+BERTScore numeric output", False, repr(e))

    print()
    print(f"==> {failures} failure(s) out of 7 checks.")
    return failures


if __name__ == "__main__":
    sys.exit(main())
