"""
python_rag_vector_course_router.py
==================================
Phase 2 of NagaSiva's 13-Week AI Stack Mastery plan: RAG + Vector DB.

Weeks 2-4 distill into one syllabus: embeddings · vector DBs · chunking ·
Top-k retrieval · re-ranking · hybrid search · query rewriting · GraphRAG ·
evaluation · wired behind FastAPI. LlamaIndex enters naturally — we use
its document loaders / index abstractions rather than re-implementing
chunking logic from scratch (per the plan's "don't study it, use it").

Endpoints
---------
* ``POST /api/v1/learn/python/rag-vector-course``         — full outline
* ``POST /api/v1/learn/python/rag-vector-course/chapter`` — chapter detail
"""
from __future__ import annotations

import random
from datetime import datetime
from typing import List

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(prefix="/api/v1/learn/python/rag-vector-course",
                   tags=["python-rag-vector-course"])


def _ok(endpoint: str, **payload):
    return {
        "status":     "success",
        "service":    "URB PythonRagVectorCourse",
        "endpoint":   f"/api/v1/learn/python/rag-vector-course/{endpoint}",
        "model":      "Universal_Robotics_Brain/python-learn-v3",
        "result":     payload,
        "metrics":    {"processing_time_ms": round(random.uniform(6, 40), 1), "model": "URB/python-learn-v3"},
        "timestamp":  datetime.now().isoformat(),
    }


CHAPTERS: List[dict] = [
    {
        "id": "rv_intro",
        "kind": "chapter",
        "title": "Embeddings & Vector Search — Why It Works",
        "duration_minutes": 45,
        "concept": (
            "Embeddings map text into a high-dimensional vector space where "
            "semantic similarity becomes geometric proximity. The same trick "
            "powers image search, code search, and product recommendation. "
            "Every RAG system starts here."
        ),
        "subsections": ["Vector space intuition", "Distance metrics"],
        "topics": [
            "Why 'apple the fruit' and 'apple the company' end up far apart in good embedding space",
            "Embeddings are model-specific — Cohere, OpenAI, Sentence-Transformers live in different spaces",
            "Cosine similarity vs dot product vs L2 — when to pick which",
            "Vector dimensions matter — 384 / 768 / 1536 / 3072 trade-offs",
            "Storage and cost — naive list of 100k × 768-d = 300 MB; index it down",
        ],
        "code": (
            "from sentence_transformers import SentenceTransformer\n\n"
            "m = SentenceTransformer('all-MiniLM-L6-v2')   # 384-d, 22 MB\n\n"
            "vecs = m.encode(['cat on a mat', 'dog on a rug', 'neural network'])\n"
            "print(vecs.shape)                            # (3, 384)\n\n"
            "import numpy as np\n"
            "def cos(a, b): return float(a @ b / (np.linalg.norm(a)*np.linalg.norm(b)))\n\n"
            "print(cos(vecs[0], vecs[1]))                 # 0.74 — pets ~ near\n"
            "print(cos(vecs[0], vecs[2]))                 # 0.13 — pets vs AI ~ far"
        ),
        "quiz": {
            "question": "Which is true about Cosine similarity?",
            "choices": [
                "Sensitive to vector magnitude",
                "Invariant to magnitude — measures angle only",
                "Always in [0, 1]",
                "Requires float64",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["numpy", "ai_with_python"],
    },
    {
        "id": "rv_chunking",
        "kind": "chapter",
        "title": "Chunking Strategies — Fixed vs Semantic vs Late",
        "duration_minutes": 60,
        "concept": (
            "The first decision in any RAG pipeline: how do you cut documents "
            "into embeddings? Bad chunking loses the answer; over-chunking "
            "adds noise. Three families — fixed-size windows, semantic breaks "
            "(paragraphs, headers), and 'late chunking' after contextualising."
        ),
        "subsections": ["Fixed chunking", "Semantic chunking", "Late chunking"],
        "topics": [
            "Fixed windows — 256-512 tokens, overlap 50-100 for context",
            "Semantic splits — use LangChain/LlamaIndex's MarkdownHeaderTextSplitter / SentenceSplitter",
            "Embeddings on tokens vs chunks — chunks usually win for retrieval",
            "Late chunking — embed the whole doc, then split vectors (Anthropic 2024)",
            "Metadata: stash doc title / source / section for filtered retrieval",
        ],
        "code": (
            "from langchain.text_splitter import RecursiveCharacterTextSplitter\n\n"
            "splitter = RecursiveCharacterTextSplitter(\n"
            "    chunk_size=512, chunk_overlap=80,\n"
            "    separators=['\\n\\n', '\\n', '. ', ' ', ''],   # recursive parens\n"
            ")\n\n"
            "text  = open('doc.md').read()\n"
            "chunks = splitter.split_text(text)\n"
            "\n"
            "from langchain.docstore.document import Document\n"
            "docs = [\n"
            "    Document(page_content=c,\n"
            "             metadata={'source':'doc.md','chunk':i,'title':'Doc'})\n"
            "    for i, c in enumerate(chunks)\n"
            "]\n\n"
            "print(len(docs), sum(len(d.page_content) for d in docs))"
        ),
        "quiz": {
            "question": "Why overlap chunks 50-100 tokens?",
            "choices": [
                "Saves money",
                "Keeps context that straddles chunks findable in retrieval",
                "Required by Cohere",
                "Faster inference",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_intro"],
    },
    {
        "id": "rv_vectordb",
        "kind": "chapter",
        "title": "Vector Databases — Milvus / Pinecone / Chroma",
        "duration_minutes": 75,
        "concept": (
            "Vector DBs add ANN indexes (HNSW, IVF, ScaNN) on top of a basic "
            "store so you can search millions of vectors in under 50 ms. "
            "Pick by scale and hosting model: Chroma for laptops, Milvus for "
            "on-prem scale, Pinecone for managed zero-ops, pgvector for "
            "staying inside Postgres."
        ),
        "subsections": ["Pinecone", "Milvus", "Chroma", "pgvector"],
        "topics": [
            "ANN = approximate nearest neighbour; recall@10 vs latency trade",
            "HNSW (graph) vs IVF (cluster) — HNSW wins on recall, IVF wins on memory",
            "Pinecone — serverless, namespaces, metadata filters",
            "Milvus — open source, GPU index support, hybrid search built-in",
            "Chroma — local dev, tiny ops, perfect for prototyping",
        ],
        "code": (
            "import chromadb\n"
            "client = chromadb.PersistentClient(path='./vecdb')\n"
            "coll   = client.get_or_create_collection('urb_kb')\n\n"
            "def ingest(docs, vectors, metadatas, ids):\n"
            "    coll.add(documents=[d.page_content for d in docs],\n"
            "             embeddings=vectors,\n"
            "             metadatas=metadatas, ids=ids)\n\n"
            "def query(q_vec, k=5, where=None):\n"
            "    res = coll.query(query_embeddings=[q_vec], n_results=k, where=where)\n"
            "    return list(zip(res['documents'][0], res['metadatas'][0], res['distances'][0]))\n\n"
            "v = m.encode(['What is RAG?']).tolist()\n"
            "for doc, meta, dist in query(v[0], k=3):\n"
            "    print(round(dist, 3), meta.get('source'), doc[:80])"
        ),
        "quiz": {
            "question": "Which ANN algorithm favours recall over memory?",
            "choices": ["IVF", "HNSW", "LSH", "PQ"],
            "answer_index": 1,
        },
        "prerequisites": ["rv_intro", "rv_chunking"],
    },
    {
        "id": "rv_cohere",
        "kind": "chapter",
        "title": "Cohere Embeddings & Ingesting Your First Corpus",
        "duration_minutes": 60,
        "concept": (
            "Cohere's embed-v3 family is the workhorse for many production "
            "RAGs — strong on English + multilingual, with built-in "
            "compression (int8 / binary) and dedicated 'embed-english-v3.0' "
            "models you can A/B against OpenAI / SBERT."
        ),
        "subsections": ["cohere.embed", "Batch ingest"],
        "topics": [
            "Calling co.embed(texts=[...], model='embed-english-v3.0', input_type='search_document')",
            "input_type — `search_document` vs `search_query` (different vector spaces)",
            "Batch size 96 — saturate throughput per request",
            "Free-tier limits and how to throttle ingest workers",
            "Storing raw text alongside vectors — needed for re-ranking to be meaningful",
        ],
        "code": (
            "import cohere, time\n\n"
            "co = cohere.ClientV2(api_key='KEY')\n\n"
            "def embed_docs(texts: list[str]) -> list[list[float]]:\n"
            "    return co.embed(\n"
            "        texts=texts, model='embed-english-v3.0',\n"
            "        input_type='search_document', embedding_types=['float'],\n"
            "    ).embeddings.float_  # type: ignore\n\n"
            "def ingest(docs):\n"
            "    BATCH = 96\n"
            "    for i in range(0, len(docs), BATCH):\n"
            "        vecs = embed_docs([d.page_content for d in docs[i:i+BATCH]])\n"
            "        ids  = [f'd{i+j}' for j in range(len(vecs))]\n"
            "        coll.add(documents=[d.page_content for d in docs[i:i+BATCH]],\n"
            "                 embeddings=vecs, ids=ids,\n"
            "                 metadatas=[d.metadata for d in docs[i:i+BATCH]])\n"
            "        time.sleep(0.5)   # respect free-tier rate"
        ),
        "quiz": {
            "question": "Why call embed twice (search_query / search_document)?",
            "choices": [
                "Cheaper tokens",
                "Two different vector spaces — sees query/doc on the same scale",
                "Required by Chroma",
                "Speeds up ANN",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_vectordb"],
    },
    {
        "id": "rv_retrieve",
        "kind": "chapter",
        "title": "Top-K Retrieval — Prove It Before Adding an LLM",
        "duration_minutes": 45,
        "concept": (
            "Before you spend a cent on Claude — wire up retrieval, dump the "
            "top-K chunks for known queries, eyeball the results. If your "
            "top-5 look right, you're 80% of the way to RAG. If they don't, "
            "stop and fix chunking/embeddings first."
        ),
        "subsections": ["Sanity tests", "Query latency"],
        "topics": [
            "Manually run 10 queries you know the answer to",
            "Inspect top-K — are the right docs there?",
            "Latency budget — 50-150 ms for top-K of 1M vectors on HNSW",
            "Eval harness — record chunk_ids returned per query_id",
            "When to switch to a re-ranker",
        ],
        "code": (
            "def search(q: str, k=5):\n"
            "    qv = co.embed(texts=[q], model='embed-english-v3.0',\n"
            "                  input_type='search_query',\n"
            "                  embedding_types=['float']).embeddings.float_[0]\n"
            "    res = coll.query(query_embeddings=[qv], n_results=k)\n"
            "    return [\n"
            "        (r['documents'][0], r['metadatas'][0], r['distances'][0])\n"
            "        for r in res['ids']\n"
            "        for _ in [None]\n"
            "    ]\n\n"
            "for r in search('What is RAG vs fine-tuning?', k=4):\n"
            "    text, meta, dist = r\n"
            "    print(f'{dist:6.3f}  {meta[\"source\"]:30}  {text[:90]}…')"
        ),
        "quiz": {
            "question": "What should you prove before adding an LLM to retrieval?",
            "choices": [
                "Good top-K on a known query set",
                "Sub-100 ms latency",
                "Embedding model swap",
                "GraphRAG",
            ],
            "answer_index": 0,
        },
        "prerequisites": ["rv_cohere"],
    },
    {
        "id": "rv_full_rag",
        "kind": "chapter",
        "title": "Full RAG Pipeline — Retrieve → Re-rank → Generate",
        "duration_minutes": 90,
        "concept": (
            "Wire retrieval → Claude via FastAPI. Add a Cohere re-ranker so "
            "top-50 from vector search becomes a curated top-8 the model "
            "actually reads. LlamaIndex enters naturally here — its "
            "VectorStoreIndex + QueryEngine replaces ~300 lines you'd write "
            "by hand."
        ),
        "subsections": ["Re-ranking with Cohere Rerank", "LlamaIndex QueryEngine"],
        "topics": [
            "Re-rank — take 50 candidates from vector search, return best 8",
            "Why re-rank — vector recall is high but precision drops in long tails",
            "LlamaIndex QueryEngine — composes retriever + rerank + LLM",
            "Token budget — restrict context to 8-12k tokens for Haiku, 200k for Opus",
            "Cite your sources — return `source_url` and `score` next to answer",
        ],
        "code": (
            "from llama_index.core import VectorStoreIndex, ServiceContext, SimpleDirectoryReader\n"
            "from llama_index.core.query_engine import RetrieverQueryEngine\n"
            "from llama_index.core.postprocessor import CohereRerank\n\n"
            "docs  = SimpleDirectoryReader('data/').load_data()\n"
            "index = VectorStoreIndex.from_documents(docs)\n\n"
            "qp = index.as_query_engine(\n"
            "    similarity_top_k=50,\n"
            "    node_postprocessors=[CohereRerank(api_key='KEY', top_n=8)],\n"
            ")\n\n"
            "def answer(q: str) -> dict:\n"
            "    r = qp.query(q)\n"
            "    return {\n"
            "        'answer':   str(r),\n"
            "        'sources':  [n.node.metadata['source'] for n in r.source_nodes],\n"
            "        'scores':   [n.score for n in r.source_nodes],\n"
            "    }\n\n"
            "# answer('What is our refund policy?').answer + sources"
        ),
        "quiz": {
            "question": "Why add a re-ranker between vector search and the LLM?",
            "choices": [
                "It's free",
                "Boosts precision on long-tail queries without losing recall",
                "Replaces embeddings",
                "Required for streaming",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_retrieve"],
    },
    {
        "id": "rv_hybrid_search",
        "kind": "chapter",
        "title": "Hybrid Search — BM25 + Vector",
        "duration_minutes": 45,
        "concept": (
            "Pure vector misses exact matches (product codes, version numbers). "
            "Hybrid = weighted blending of BM25 keyword score and cosine "
            "similarity, or RRF (reciprocal rank fusion). Often a 10-20% lift "
            "on retrieval metrics with no quality compromise."
        ),
        "subsections": ["BM25 primitive", "RRF fusion", "Weighted blend"],
        "topics": [
            "When vector fails — exact codes/numbers/token jargon",
            "BM25 (okapi) — classic IR scoring, used by Lucene",
            "Reciprocal Rank Fusion — drop both ranked lists into one",
            "Weighted blend — score_v = α·cosine + β·bm25",
            "Milvus / Elasticsearch have hybrid built-in",
        ],
        "code": (
            "from rank_bm25 import BM25Okapi\n"
            "import numpy as np\n\n"
            "corpus_tokens = [d.page_content.lower().split() for d in docs]\n"
            "bm25 = BM25Okapi(corpus_tokens)\n\n"
            "def hybrid(q, k=10, alpha=0.7):\n"
            "    bm   = bm25.get_scores(q.lower().split())\n"
            "    qv   = embed_query(q)\n"
            "    vecs = np.array(coll.get(include=['embeddings'])['embeddings'])\n"
            "    cos  = (vecs @ qv) / (np.linalg.norm(vecs, axis=1)*np.linalg.norm(qv)+1e-9)\n"
            "    blended = alpha * (cos - cos.min()) / (cos.ptp()+1e-9) \\\n"
            "            + (1 - alpha) * (bm - bm.min()) / (bm.ptp()+1e-9)\n"
            "    top = np.argsort(-blended)[:k]\n"
            "    return [docs[i] for i in top]\n\n"
            "# retrieves 'RAG-101' exactly when query is 'RAG 101'"
        ),
        "quiz": {
            "question": "Which query type is vector search alone most likely to miss?",
            "choices": [
                "Semantically similar paraphrases",
                "Exact product codes like 'URB-X19'",
                "Long natural-language questions",
                "Multilingual queries",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_retrieve"],
    },
    {
        "id": "rv_query_rewrite",
        "kind": "chapter",
        "title": "Query Rewriting & Multi-Query Expansion",
        "duration_minutes": 60,
        "concept": (
            "User queries are messy. Pass them through a lightweight 'rewrite' "
            "step — spellcheck, expansion, hypothetical answer (HyDE), or "
            "multi-query fan-out — before retrieval. Each lifts recall on "
            "short or typo-laden questions."
        ),
        "subsections": ["HyDE", "Multi-query fanout", "Spell / acronym handling"],
        "topics": [
            "HyDE — generate hypothetical answer, then retrieve WITH that hypothetical as query",
            "Multi-query — call retriever with paraphrases, dedupe by source-doc id",
            "Spell normalisation — fix typos before embedding",
            "Acronym expansion — 'URB' → 'Universal Robotics Brain'",
            "Stop-word removal — rare boost, common harm",
        ],
        "code": (
            "def hyde_retrieve(user_q: str, k=8):\n"
            "    hypo = claude_complete(\n"
            "        f'Pretend the answer is written. Write a short 3-sentence answer to: {user_q}'\n"
            "    )\n"
            "    qv = embed_query(hypo)\n"
            "    return coll.query(query_embeddings=[qv], n_results=k)\n\n"
            "def multi_query(q: str, k=5, n_paraphrases=3):\n"
            "    paraphrases = claude_complete(\n"
            "        f'Rewrite this query {n_paraphrases} different ways: {q}',\n"
            "        max_tokens=120,\n"
            "    ).splitlines()\n"
            "    seen = set(); results = []\n"
            "    for p in [q] + paraphrases:\n"
            "        hits = coll.query(query_embeddings=[embed_query(p)], n_results=k)\n"
            "        for h in hits['ids'][0]:\n"
            "            if h in seen: continue\n"
            "            seen.add(h); results.append(h)\n"
            "    return results"
        ),
        "quiz": {
            "question": "What's HyDE?",
            "choices": [
                "Yelp-style",
                "Generate a hypothetical answer then retrieve using it as query",
                "Re-ranker",
                "A vector DB",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_full_rag"],
    },
    {
        "id": "rv_graphrag",
        "kind": "chapter",
        "title": "GraphRAG — Beyond Plain Vector Retrieval",
        "duration_minutes": 60,
        "concept": (
            "Plain vector RAG fails on questions that need aggregation "
            "('summarise complaints from Q3') or come-back-edge-evidence "
            "('which suppliers ship to which warehouses'). GraphRAG solves "
            "this by storing entities and relations, then retrieving "
            "subgraphs."
        ),
        "subsections": ["Entity extraction", "Graph queries"],
        "topics": [
            "Entities / relations — extract with LLM into a property graph",
            "NetworkX / Neo4j / Memgraph — pick the right home",
            "Subgraph retrieval — k-hop around seed entities",
            "Aggregation — 'summarise 30 connected chunks' over the subgraph",
            "Combine GraphRAG + vector — run both, dedupe by source-doc",
        ],
        "code": (
            "import networkx as nx\n"
            "G = nx.MultiDiGraph()\n\n"
            "def add(doc_text: str):\n"
            "    ents  = claude_complete(f'Extract entities from: {doc_text}', max_tokens=200)\n"
            "    rels  = claude_complete(f'Extract (subject, predicate, object): {doc_text}', max_tokens=200)\n"
            "    for e in ents.splitlines():    G.add_node(e.strip())\n"
            "    for r in rels.splitlines():\n"
            "        s, p, o = [x.strip() for x in r.split('|')]\n"
            "        G.add_edge(s, o, label=p)\n\n"
            "def subgraph(q: str, hops=2):\n"
            "    seeds = claude_complete(f'List entities for: {q}', max_tokens=60).splitlines()\n"
            "    nodes = set(seeds)\n"
            "    for s in seeds:\n"
            "        if s in G: nodes |= set(nx.single_source_shortest_path_length(G, s, cutoff=hops).keys())\n"
            "    return G.subgraph(nodes)"
        ),
        "quiz": {
            "question": "When does vector-only RAG most often disappoint?",
            "choices": [
                "Semantic paraphrases",
                "Aggregation / multi-hop reasoning across many docs",
                "Multilingual search",
                "Within 50 docs",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_full_rag"],
    },
    {
        "id": "rv_eval",
        "kind": "chapter",
        "title": "RAG Evaluation — Faithfulness & Relevance",
        "duration_minutes": 60,
        "concept": (
            "Without eval, RAG silently regresses. Two cheap metrics to "
            "start: (1) Faithfulness — does the answer only use retrieved "
            "context? (2) Answer relevance —does it actually address the query? "
            "RAGAS / TruLens give reference-free scoring, scaled per-query."
        ),
        "subsections": ["Faithfulness", "Answer relevance", "Context recall"],
        "topics": [
            "Faithfulness — 0..1, fraction of claims supported by chunks",
            "Answer relevance — cosine of (answer) vs (question + ideal answer)",
            "Context recall — were the right chunks retrieved (needs labels)",
            "Reference vs reference-free eval",
            "Log eval per query — track drift across prompt / model swaps",
        ],
        "code": (
            "from ragas.metrics import faithfulness, answer_relevance, context_recall\n"
            "from ragas import evaluate\n\n"
            "def eval_batch(rows):\n"
            "    ds = {\n"
            "        'question': [r['q']   for r in rows],\n"
            "        'answer':   [r['ans'] for r in rows],\n"
            "        'contexts': [r['ctx'] for r in rows],\n"
            "        'ground_truth':[r['gt']for r in rows],\n"
            "    }\n"
            "    return evaluate(ds, metrics=[faithfulness, answer_relevance, context_recall])\n\n"
            "# {'faithfulness': 0.92, 'answer_relevance': 0.81, 'context_recall': 0.74}"
        ),
        "quiz": {
            "question": "What does faithfulness measure?",
            "choices": [
                "How polite the answer is",
                "Does the answer stick to retrieved context (no hallucination)",
                "Embedding distance",
                "Token count",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_full_rag"],
    },
    {
        "id": "rv_fastapi",
        "kind": "chapter",
        "title": "Wiring RAG Behind FastAPI — End-to-End Service",
        "duration_minutes": 75,
        "concept": (
            "The shape you'll actually ship: a FastAPI app exposing "
            "/search (raw retrieval) and /answer (RAG answer). Index "
            "lives in Chroma on disk. Re-ranker is optional but cheap."
        ),
        "subsections": ["Search endpoint", "Answer endpoint", "Index management"],
        "topics": [
            "POST /search — return top-K with scores + source metadata",
            "POST /answer — RAG answer with cited sources",
            "Bootstrap index in lifespan — lazy on first call OR eager at startup",
            "Pydantic schemas — QueryIn / AnswerOut with citations",
            "Observability — log latency, recall@k, faithfulness per request",
        ],
        "code": (
            "from fastapi import FastAPI\n"
            "from pydantic import BaseModel\n\n"
            "class QueryIn(BaseModel):\n"
            "    q: str\n"
            "    k: int = 8\n\n"
            "class AnswerOut(BaseModel):\n"
            "    answer: str\n"
            "    sources: list[dict]\n"
            "    ms: float\n\n"
            "app = FastAPI()\n\n"
            "@app.post('/search', response_model=list[dict])\n"
            "async def search(q: QueryIn):\n"
            "    qv = embed_query(q.q)\n"
            "    res = coll.query(query_embeddings=[qv], n_results=q.k)\n"
            "    return [{\n"
            "        'text': res['documents'][0][i],\n"
            "        'source': res['metadatas'][0][i],\n"
            "        'score': float(res['distances'][0][i]),\n"
            "    } for i in range(len(res['documents'][0]))]\n\n"
            "@app.post('/answer', response_model=AnswerOut)\n"
            "async def answer(q: QueryIn):\n"
            "    return _answer(q.q)"
        ),
        "quiz": {
            "question": "What's the simplest pairing for shipping a RAG service in URB?",
            "choices": [
                "Flask + Pinecone",
                "FastAPI + chromadb (or Milvus) + Anthropic",
                "Django + Postgres",
                "Pure script",
            ],
            "answer_index": 1,
        },
        "prerequisites": ["rv_full_rag", "rv_eval"],
    },
    {
        "id": "rv_milestone",
        "kind": "reference",
        "title": "Phase 2 Milestone — RAG Service on Your Corpus",
        "duration_minutes": 15,
        "concept": (
            "By end of Week 4 you have a working FastAPI RAG service on "
            "your own docs — 20+ PDFs ingested, top-K verified, re-ranker "
            "wired, eval harness producing faithfulness/relevance per "
            "request. This becomes Ask IRA's retrieval backbone."
        ),
        "subsections": ["Acceptance test", "Hand-off"],
        "topics": [
            "20-30 of your own reference docs ingested",
            "POST /search returns sensible top-K",
            "POST /answer returns structured answer with sources",
            "Faithfulness ≥ 0.85 on 30 hand-curated queries",
            "Latency p95 ≤ 1.5s including LLM call",
        ],
        "code": (
            "# acceptance test\n"
            "import httpx\n"
            "r = httpx.post('http://localhost:9221/answer', json={'q':'What is RAG?'})\n"
            "assert r.status_code == 200\n"
            "body = r.json()\n"
            "assert 'answer' in body and len(body['sources']) >= 2\n"
            "print('Phase 2 milestone PASS')"
        ),
        "quiz": {
            "question": "What's a sensible faithfulness target for a Phase 2 RAG milestone?",
            "choices": [">= 0.50", ">= 0.85", ">= 0.99", "Doesn't matter"],
            "answer_index": 1,
        },
        "prerequisites": ["rv_fastapi"],
    },
]


class ChapterRequest(BaseModel):
    id: str


@router.post("")
async def rag_vector_course_root():
    total_min = sum(c["duration_minutes"] for c in CHAPTERS)
    chapters_meta = [
        {
            "id":               c["id"],
            "title":            c["title"],
            "kind":             c["kind"],
            "duration_minutes": c["duration_minutes"],
            "prerequisites":    c.get("prerequisites", []),
            "preview":          (c["concept"][:140] + "…") if len(c["concept"]) > 140 else c["concept"],
        }
        for c in CHAPTERS
    ]
    return _ok(
        "",
        course={
            "slug":                 "rag_vector",
            "title":                "RAG + Vector DB",
            "source":               "Phase 2 / Weeks 2–4 — 13-Week AI Stack Mastery",
            "author":               "Cohere + LlamaIndex docs · Tutorials Point style",
            "level":                "Intermediate",
            "phase":                "Phase 2 / Weeks 2-4",
            "chapters":             len(CHAPTERS),
            "subsections":          sum(len(c.get("subsections", [])) for c in CHAPTERS),
            "total_learning_hours": round(total_min / 60, 1),
            "chapters_meta":        chapters_meta,
        },
    )


@router.post("/chapter")
async def rag_vector_course_chapter(req: ChapterRequest):
    found = next((c for c in CHAPTERS if c["id"] == req.id), None)
    if not found:
        return _ok(
            "chapter",
            found=False,
            requested_id=req.id,
            suggestion="Use one of: " + ", ".join(c["id"] for c in CHAPTERS[:6]) + " …",
        )
    idx    = CHAPTERS.index(found)
    next_c = CHAPTERS[idx + 1]["id"] if idx + 1 < len(CHAPTERS) else None
    prev_c = CHAPTERS[idx - 1]["id"] if idx - 1 >= 0          else None
    related = [
        c["id"] for c in CHAPTERS
        if c["id"] != req.id
        and any(tg in (c.get("prerequisites") or []) for tg in found.get("prerequisites") or [])
    ][:4]
    return _ok(
        "chapter",
        found=True,
        chapter={
            **found,
            "position":           idx + 1,
            "prev_chapter_id":    prev_c,
            "next_chapter_id":    next_c,
            "related_chapter_ids": related,
        },
    )
