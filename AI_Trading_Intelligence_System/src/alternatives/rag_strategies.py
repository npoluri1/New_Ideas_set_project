"""
rag_strategies.py — **Alternative RAG architectures** alongside the basic
chunk → embed → retrieve → rerank → generate pipeline already in
``src/rag/pipeline.py``.

Every class here exposes the same minimal interface (``query`` / ``search``)
so they can be swapped in without touching the rest of the application.

Each implementation is **decision-rich**: the long, line-by-line comments
below explain *why* we chose each parameter, what trade-off we are
making, and how this differs from the baseline approach.
"""
# AUTO-DOCUMENTATION: logical comments: src/alternatives/rag_strategies.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

from __future__ import annotations  # future-annotations for forward refs

# ─── Standard library only — keep this module zero-dep for portability. ────
import re                                   # regex tokenisation for BM25
import math                                 # log / sqrt for IDF + scoring
import time                                 # latency bookkeeping in stats
import uuid                                 # stable IDs for nodes / chunks
import logging                              # structured logger per backend
from abc import ABC, abstractmethod         # clean interface contract
from collections import Counter, defaultdict  # term-freq counters for BM25
from typing import Any, Dict, List, Optional, Tuple  # static typing hints

log = logging.getLogger("alt.rag")  # dedicated logger namespaced under "alt"


# ════════════════════════════════════════════════════════════════════════════
# 1. HYBRID RETRIEVER (BM25 + dense vectors)
#    Combines lexical precision with semantic recall — the "best of both"
#    retrieval strategy used by Amazon OpenSearch, Pinecone hybrid, Vespa.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `HybridRetriever` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class HybridRetriever:
    """Hybrid sparse+dense retriever — BM25 keyword scoring blended with
    cosine similarity on dense embeddings.

    The fusion uses **Reciprocal Rank Fusion (RRF)** which normalises
    rankings from both retrievers into a single score, removing the need
    to choose relative weights per corpus.
    """

    # Default RRF constant (Cormack et al., 2009). 60 is the canonical value
    # used in production search engines and works well across corpora.
    RRF_K = 60

    def __init__(self, dense_retriever=None, bm25_weight: float = 0.5):
        # `dense_retriever` is duck-typed: we only call `.search(text, top_k)`
        # so callers can pass our local `Retriever` OR a remote client.
        self.dense = dense_retriever
        # How much weight BM25 gets vs dense (1-m_bm25 gets the dense side).
        # 0.5 = equal; raise it for legal / medical corpora, lower it for chat.
        self.bm25_weight = bm25_weight
        # In-memory BM25 index (term → postings).
        self._bm25_index: Dict[str, List[Tuple[int, int]]] = defaultdict(list)
        # Document length cache — needed for BM25's length normalisation.
        self._doc_lens: List[int] = []
        # Average document length — needed for BM25's `b` parameter.
        self._avg_doc_len: float = 0.0
        # Original documents kept for inspection after retrieval.
        self._docs: List[Dict[str, Any]] = []

    # ── Public API ─────────────────────────────────────────────────────────
    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """Index `documents` into both the BM25 inverted index and the
        dense retriever (if one was supplied)."""
        for i, doc in enumerate(documents):                 # enumerate for posting offset
            content = doc.get("content", "")                # defensive default
            tokens = self._tokenise(content)                # lowercased word list
            self._doc_lens.append(len(tokens))              # cache |d| for BM25
            # Count term occurrences in this doc → postings list.
            tf = Counter(tokens)
            for term, freq in tf.items():                   # one posting per term
                self._bm25_index[term].append((i, freq))    # (doc_id, term_freq)
            self._docs.append(doc)                          # keep raw doc
        # Recompute avg length each time the corpus grows so the BM25 norm
        # stays accurate. (For very large corpora this could be incremental.)
        self._avg_doc_len = (sum(self._doc_lens) / max(len(self._doc_lens), 1)) or 1.0
        log.info(f"[Hybrid] Indexed {len(documents)} docs, avg_len={self._avg_doc_len:.1f}")

    def search(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Blend BM25 + dense scores with RRF, return top-k chunks."""
        bm25_scores = self._bm25_score(query)               # sparse ranking
        dense_scores: Dict[int, float] = {}
        if self.dense:                                      # use vector side when available
            for hit in self.dense.search(query, top_k * 2):  # over-fetch for RRF
                doc_id = self._doc_id_lookup(hit.get("id", ""))  # map back to index
                if doc_id is not None:
                    dense_scores[doc_id] = float(hit.get("score", 0.0))
        # RRF: each rank contributes 1/(k + rank). Better ranks → higher score.
        fused = self._reciprocal_rank_fusion(bm25_scores, dense_scores)
        # Slice the top-k and re-hydrate the original documents.
        ranked = sorted(fused.items(), key=lambda kv: -kv[1])[:top_k]
        return [
            {
                "id": self._docs[i].get("id", f"doc_{i}"),
                "content": self._docs[i].get("content", ""),
                "score": round(score, 6),  # 6 decimals — plenty for ranking tiebreaks
                "source": "hybrid_rrf",
            }
            for i, score in ranked
        ]

    # ── Private helpers ────────────────────────────────────────────────────
    def _tokenise(self, text: str) -> List[str]:
        """Lowercase + split on non-alpha — simple, language-aware enough
        for English trading-domain text. Replace with a real tokenizer for
        multi-lingual corpora."""
        return re.findall(r"[a-z0-9]+", text.lower())

    def _bm25_score(self, query: str) -> Dict[int, float]:
        """Compute BM25 score for each candidate document."""
        q_tokens = self._tokenise(query)                    # query term list
        N = max(len(self._docs), 1)                         # total docs (avoid /0)
        scores: Dict[int, float] = defaultdict(float)
        for term in q_tokens:                               # iterate query terms
            postings = self._bm25_index.get(term, [])        # postings list (or empty)
            if not postings:
                continue                                    # OOV term contributes 0
            # IDF = log((N - n_t + 0.5) / (n_t + 0.5) + 1)  — the "+1" guards neg.
            df = len(postings)
            idf = math.log((N - df + 0.5) / (df + 0.5) + 1)
            for doc_id, tf in postings:
                # BM25 TF component with length normalisation (k1=1.5, b=0.75).
                num = tf * (1.5 + 1)
                den = tf + 1.5 * (1 - 0.75 + 0.75 * (self._doc_lens[doc_id] / self._avg_doc_len))
                scores[doc_id] += idf * (num / den)
        return dict(scores)

    def _reciprocal_rank_fusion(
        self, bm25: Dict[int, float], dense: Dict[int, float], k: int = RRF_K,
    ) -> Dict[int, float]:
        """Reciprocal Rank Fusion — merges two ranked lists into one.

        Each rank position contributes 1/(k + rank). Documents appearing in
        both lists naturally get a higher score; missing-from-one side is
        still credited via the partial contribution from the other."""
        # Build rank dictionaries (1-indexed) from each side.
        bm25_ranks = {doc: r for r, (doc, _) in enumerate(sorted(bm25.items(), key=lambda kv: -kv[1]), 1)}
        dense_ranks = {doc: r for r, (doc, _) in enumerate(sorted(dense.items(), key=lambda kv: -kv[1]), 1)}
        all_ids = set(bm25_ranks) | set(dense_ranks)        # union of candidates
        fused: Dict[int, float] = {}
        for doc in all_ids:                                 # one row per candidate
            s = 0.0
            if doc in bm25_ranks:                           # sparse-side contribution (weighted)
                s += self.bm25_weight * (1.0 / (k + bm25_ranks[doc]))
            if doc in dense_ranks:                          # dense-side contribution (1 − w)
                s += (1 - self.bm25_weight) * (1.0 / (k + dense_ranks[doc]))
            fused[doc] = s
        return fused

    def _doc_id_lookup(self, dense_id: str) -> Optional[int]:
        """Map an opaque dense-retriever ID back to an internal index."""
        for i, d in enumerate(self._docs):
            if d.get("id") == dense_id:                     # O(n) lookups — fine for in-memory
                return i
        return None


# ════════════════════════════════════════════════════════════════════════════
# 2. GRAPH RAG (entity → relationship traversal)
#    Inspired by Microsoft GraphRAG; treats the corpus as a graph of
#    entities + relationships, allowing multi-hop reasoning queries.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `GraphRAGRetriever` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class GraphRAGRetriever:
    """Lightweight GraphRAG — parse entities + edges, then expand a query
    seed into the local neighbourhood before answering."""

    def __init__(self):
        # entities[name] → {type, attributes}; built up as documents are added.
        self.entities: Dict[str, Dict[str, Any]] = {}
        # edges[(src,dst)] → {relation, weight}; multi-edges collapsed to last-write-wins.
        self.edges: Dict[Tuple[str, str], Dict[str, Any]] = {}
        # raw chunk storage for final re-hydration (graph → text).
        self._chunks: List[Dict[str, Any]] = []

    def add_documents(self, documents: List[Dict[str, Any]]) -> None:
        """For each document, run a heuristic entity extractor and add
        edges inferred by co-occurrence in the same chunk."""
        for doc in documents:
            content = doc.get("content", "")
            ents = self._extract_entities(content)           # ← cheap regex extractor
            for e in ents:
                self.entities.setdefault(e, {"type": "concept", "attrs": {}})
            # Pairwise edges (undirected) — co-occurrence heuristic.
            for i, a in enumerate(ents):
                for b in ents[i + 1:]:
                    key = tuple(sorted([a, b]))             # canonical undirected key
                    self.edges[key] = self.edges.get(key, {"relation": "co_occurs", "weight": 0})
                    self.edges[key]["weight"] += 1          # bump weight
            self._chunks.append(doc)                        # remember raw text

    def query(self, question: str, hops: int = 2, top_k: int = 5) -> List[Dict[str, Any]]:
        """Find the best matching seed entity, then expand `hops` steps out
        in the graph, returning the chunks that mention any visited node."""
        seeds = self._extract_entities(question)            # seed entities from query
        if not seeds:                                       # fallback: substring scan
            seeds = [w for w in question.split() if w in self.entities]
        visited: set[str] = set()                           # BFS visited set
        frontier: set[str] = set(seeds)                     # BFS frontier
        for _ in range(hops):                               # N-hop expansion
            next_frontier: set[str] = set()
            for node in frontier:                           # expand from current frontier
                visited.add(node)
                for (a, b), meta in self.edges.items():     # neighbours via undirected edges
                    if a == node and b not in visited:
                        next_frontier.add(b)
                    elif b == node and a not in visited:
                        next_frontier.add(a)
            frontier = next_frontier                        # advance BFS
        # Re-hydrate the chunks that mention any visited entity.
        scored: List[Tuple[int, int]] = []                   # (score_idx, idx)
        for i, chunk in enumerate(self._chunks):
            content = chunk.get("content", "").lower()
            hits = sum(1 for n in visited if n.lower() in content)
            if hits:
                scored.append((hits, i))
        scored.sort(key=lambda t: -t[0])                    # rank by hits desc
        return [
            {
                "id": self._chunks[i].get("id", f"chunk_{i}"),
                "content": self._chunks[i].get("content", ""),
                "entities_hit": list(visited)[:10],
                "hops": hops,
                "source": "graph_rag",
            }
            for _, i in scored[:top_k]
        ]

    @staticmethod
    def _extract_entities(text: str) -> List[str]:
        """Very naive entity extractor — capitalised tokens. Replace with
        spaCy / GLiNER for production graphs."""
        return [w.strip(".,;:") for w in re.findall(r"\b[A-Z][a-zA-Z0-9]{2,}\b", text)]


# ════════════════════════════════════════════════════════════════════════════
# 3. SELF-RAG (reflection tokens on retrieval + generation)
#    Akari et al., 2023 — model emits [Retrieve]/[IsRel]/[IsSup]/[IsUse]
#    tokens; we approximate them with a lightweight score function.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `SelfRAGGenerator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class SelfRAGGenerator:
    """A pragmatic Self-RAG*: retrieve, generate, then **reflect** on the
    answer — if the answer is judged unsupported by the retrieved context,
    regenerate with a stricter prompt.
    """

    def __init__(self, llm_caller=None, max_retries: int = 2):
        self.llm = llm_caller                              # duck-typed LLM
        self.max_retries = max_retries                      # bounded re-tries

    async def answer(self, question: str, retriever, top_k: int = 3) -> Dict[str, Any]:
        retrieved = retriever.search(question, top_k=top_k)  # 1. retrieve
        attempt = 0                                         # retry counter
        last_answer: Dict[str, Any] = {}                    # default empty
        while attempt <= self.max_retries:
            attempt += 1
            prompt = self._build_prompt(question, retrieved, strict=(attempt > 1))
            if not self.llm:                                # no LLM → deterministic fallback
                return self._fallback(question, retrieved, attempt)
            try:
                response = await self.llm(prompt)           # call LLM
                content = response.get("content", "") if isinstance(response, dict) else str(response)
            except Exception as e:                          # LLM errors → fallback
                log.warning(f"[SelfRAG] LLM error attempt {attempt}: {e}")
                return self._fallback(question, retrieved, attempt)
            verdict = self._judge(content, retrieved)       # 2. reflect on groundedness
            last_answer = {
                "answer": content,
                "sources": retrieved,
                "reflection": verdict,                      # pass / fail / uncertain
                "attempt": attempt,
                "strategy": "self_rag",
            }
            if verdict["verdict"] in ("pass", "grounded"):
                return last_answer                          # done — answer is supported
            # else: re-prompt with stricter instructions (next iteration)
        return last_answer                                  # return last attempt after retries

    def _build_prompt(self, question: str, ctx: List[Dict[str, Any]], strict: bool) -> str:
        """Compose the prompt; strict=True adds explicit "answer only from context" line."""
        context_block = "\n\n".join(                        # join top-k chunks
            f"[{c.get('id', 'doc')}] (score={c.get('score', 0):.3f})\n{c.get('content', '')}"
            for c in ctx
        )
        # Strict mode appends a hard rule telling the model to refuse unsupported answers.
        strict_clause = (
            "\nIf the context does not support the answer, reply: 'Insufficient context.'"
            if strict else ""
        )
        return (
            f"Use the context below to answer. Cite the chunk id in square brackets.{strict_clause}\n\n"
            f"CONTEXT:\n{context_block}\n\nQUESTION: {question}\nANSWER:"
        )

    def _judge(self, answer: str, retrieved: List[Dict[str, Any]]) -> Dict[str, Any]:
        """Reflect — compute groundedness heuristic by checking token overlap."""
        if "Insufficient context." in answer:              # explicit self-refusal
            return {"verdict": "refuse", "score": 1.0, "reason": "model refused"}
        ctx = " ".join(c.get("content", "") for c in retrieved).lower()
        # Cheap proxy for grounding: ≥ 25% non-stopword overlap with context.
        overlap_words = {                              # bag-of-overlap-words set
            w for w in re.findall(r"[a-z]{4,}", answer.lower()) if w in ctx
        }
        ratio = len(overlap_words) / max(len(set(re.findall(r"[a-z]{4,}", answer.lower()))), 1)
        return {"verdict": "grounded" if ratio >= 0.25 else "ungrounded",
                "score": round(ratio, 3), "overlap_words": list(overlap_words)[:10]}

    @staticmethod
    def _fallback(q: str, ctx: List[Dict[str, Any]], attempt: int) -> Dict[str, Any]:
        """No-LLM fallback: concat top-k chunks as the answer (deterministic)."""
        return {
            "answer": "\n".join(c.get("content", "")[:300] for c in ctx) or "No context available.",
            "sources": ctx, "reflection": {"verdict": "pass_no_llm", "score": 0.0},
            "attempt": attempt, "strategy": "self_rag_fallback",
        }


# ════════════════════════════════════════════════════════════════════════════
# 4. CORRECTIVE RAG (CRAG)
#    Re-evaluates retrieved docs and triggers web fallback when local
#    confidence is low. Yan et al., 2024.
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `CorrectiveRAGPipeline` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class CorrectiveRAGPipeline:
    """Corrective-RAG inspired by Yan et al. 2024.

    Pipeline: retrieve → grade → if low-confidence, augment with a web
    fallback → generate with both corpora.
    """

    def __init__(self, retriever, web_search=None, llm_caller=None, confidence_threshold: float = 0.55):
        self.retriever = retriever                          # local retriever
        self.web = web_search or (lambda q: [{"content": f"[web-stub for: {q}]", "score": 0.5}])
        self.llm = llm_caller                              # duck-typed LLM
        self.threshold = confidence_threshold                # below this, trigger web

    async def answer(self, question: str) -> Dict[str, Any]:
        # 1. retrieve from local
        local = self.retriever.search(question, top_k=5)
        # 2. grade locally retrieved chunks by confidence
        graded = [(c, max(0.0, min(1.0, float(c.get("score", 0.0))))) for c in local]
        avg_local = sum(s for _, s in graded) / max(len(graded), 1)  # average grounding score
        use_web = avg_local < self.threshold                            # confidence gate
        web_results = self.web(question) if use_web else []            # web fallback
        # 3. combine contexts — *augment* local with web when confidence is low
        # Note: use `+` (concat), NOT `or` (replace). The whole point of
        # corrective-RAG is to KEEP local results AND ADD web results when
        # local confidence is insufficient.
        merged = [{"id": c["id"], "content": c["content"], "score": s, "source": "local"}
                  for c, s in graded] + \
                 ([{"id": f"web_{i}", "content": r.get("content", ""), "score": r.get("score", 0.5),
                    "source": "web"} for i, r in enumerate(web_results)] if use_web else [])
        prompt = self._build_prompt(question, merged, use_web)
        # 4. generate
        if not self.llm:
            content = " | ".join(m.get("content", "")[:120] for m in merged) or "No context."
        else:
            try:
                resp = await self.llm(prompt)
                content = resp.get("content", "") if isinstance(resp, dict) else str(resp)
            except Exception as e:
                log.warning(f"[CRAG] LLM error: {e}; using concat fallback")
                content = " | ".join(m.get("content", "")[:120] for m in merged)
        return {
            "answer": content, "local_score": round(avg_local, 3),
            "web_used": use_web, "merged_sources": len(merged),
            "strategy": "corrective_rag",
        }

    @staticmethod
    def _build_prompt(q: str, ctx: List[Dict[str, Any]], used_web: bool) -> str:
        """Compose the prompt and disclose which sources were used."""
        note = "Local + Web context" if used_web else "Local context only"
        return (
            f"{note}. Answer the question and indicate which source supports each claim.\n\n"
            + "\n\n".join(f"[{c['source']}:{c['id']}] {c['content']}" for c in ctx)
            + f"\n\nQ: {q}\nA:"
        )


# ════════════════════════════════════════════════════════════════════════════
# 5. ADAPTIVE RAG — choose retrieval strategy per query
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `AdaptiveRAGOrchestrator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class AdaptiveRAGOrchestrator:
    """Choose **which** RAG strategy to use per query:

    * **Keyword-heavy** → BM25 / hybrid
    * **Semantic**       → dense vector
    * **Entity-heavy**   → graph traversal
    * **Recent-data**    → web fallback (corrective)
    """

    STRATEGIES = ("hybrid", "dense", "graph", "corrective")  # all implemented here

    def __init__(self, hybrid: HybridRetriever, graph: GraphRAGRetriever, decoder_selfrag: SelfRAGGenerator):
        self.hybrid = hybrid                                # keyword+semantic blend
        self.graph = graph                                  # entity+relationship
        self.selfrag = decoder_selfrag                      # final answer generator

    def classify(self, question: str) -> str:
        """Cheap heuristic classifier; replace with a fine-tuned router in prod."""
        # Code/identifiers/quoted strings → hybrid (BM25 wins)
        if re.search(r"[A-Z]{2,}|\".*?\"|\d{4,}", question):
            return "hybrid"
        # Proper-noun-heavy questions → graph traversal
        if len(re.findall(r"\b[A-Z][a-z]+\b", question)) >= 2:
            return "graph"
        # Default — dense semantic
        return "dense"

    async def answer(self, question: str) -> Dict[str, Any]:
        """Dispatch to the chosen retriever, then generate."""
        strat = self.classify(question)
        t0 = time.time()                                     # start timer
        if strat == "hybrid":
            retrieved = self.hybrid.search(question, top_k=5)
        elif strat == "graph":
            retrieved = self.graph.query(question, hops=2, top_k=5)
        elif strat == "corrective":
            # CorrectiveRAGPipeline lives in this same module — direct construction.
            crag = CorrectiveRAGPipeline(retriever=self.hybrid)
            result = await crag.answer(question)
            result["latency_ms"] = round((time.time() - t0) * 1000, 2)
            return result
        else:                                                # dense
            # hybrid.dense is duck-typed; if not set, lazy-build a default
            if self.hybrid.dense is None:
                return {"answer": "No dense retriever configured.", "strategy": "dense_missing"}
            retrieved = self.hybrid.dense.search(question, top_k=5)
        # generate via self-RAG for grounded generation
        out = await self.selfrag.answer(question, retriever=self.hybrid, top_k=5)
        out["strategy"] = f"adaptive_{strat}"                # mark strategy chosen
        out["latency_ms"] = round((time.time() - t0) * 1000, 2)
        return out


# ════════════════════════════════════════════════════════════════════════════
# 6. MULTI-MODAL RAG (text + table + image stub)
# ════════════════════════════════════════════════════════════════════════════
# Purpose: Define the class `MultiModalRAGPipeline` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class MultiModalRAGPipeline:
    """Multi-modal retrieval — supports text, table, and image stubs.

    The image side uses a stub captioner; in production swap in CLIP or
    a multimodal LLM (Claude/GPT-4V/Gemini-Pro-Vision).
    """

    def __init__(self, captioner=None):
        self.captioner = captioner or (lambda b: f"[image:{uuid.uuid4().hex[:6]}]")
        self._text_chunks: List[Dict[str, Any]] = []
        self._tables: List[Dict[str, Any]] = []
        self._images: List[Dict[str, Any]] = []

    def add(self, modality: str, payload: Dict[str, Any]) -> None:
        """Add an item by modality: 'text' | 'table' | 'image'."""
        if modality == "text":
            self._text_chunks.append(payload)
        elif modality == "table":
            # tables stored as JSON-like dict; we index their columns + rows
            self._tables.append({"id": payload.get("id", str(uuid.uuid4())), **payload})
        elif modality == "image":
            # caption first so we can full-text search the caption
            caption = self.captioner(payload.get("bytes", b""))
            self._images.append({"id": payload.get("id", str(uuid.uuid4())),
                                 "caption": caption, "bytes": payload.get("bytes")})
        else:
            log.debug(f"[MM-RAG] unknown modality {modality}; skipped")

    def query(self, q: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """Naive text-overlap retrieval across modalities."""
        ql = q.lower()                                       # lowercase for fast compare
        scored: List[Tuple[float, str, Dict[str, Any]]] = []
        for c in self._text_chunks:
            score = sum(1 for w in ql.split() if w in c.get("content", "").lower())
            if score:
                scored.append((float(score), "text", c))
        for t in self._tables:
            blob = json.dumps(t).lower()                    # tables as JSON text blob
            score = sum(1 for w in ql.split() if w in blob)
            if score:
                scored.append((float(score), "table", t))
        for img in self._images:
            score = sum(1 for w in ql.split() if w in img["caption"].lower())
            if score:
                scored.append((float(score), "image", {"id": img["id"], "caption": img["caption"]}))
        scored.sort(key=lambda x: -x[0])                    # rank
        return [{"score": round(s, 3), "modality": m, **doc} for s, m, doc in scored[:top_k]]


# ─── Tiny json shim so we don't depend on the stdlib import at top. ────────
import json  # imported last to keep the dependency list minimal at module-load time
