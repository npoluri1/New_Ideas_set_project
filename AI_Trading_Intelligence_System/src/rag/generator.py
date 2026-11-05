"""
RAG Generator — Generates responses using retrieved context.
Supports multiple generation strategies: direct, chain-of-thought, and citation-based.
"""
# AUTO-DOCUMENTATION: logical comments: src/rag/generator.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import json
import logging
from typing import Any, Dict, List, Optional, Callable

log = logging.getLogger("rag_generator")


# Purpose: Define the class `RAGGenerator` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class RAGGenerator:
    def __init__(self, llm_caller: Callable = None):
        self.llm_caller = llm_caller

    async def generate(self, query: str, context_docs: List[Dict],
                       strategy: str = "direct", **kwargs) -> Dict[str, Any]:
        context_text = "\n\n".join([
            f"[Source {i+1}] {d['content']}" for i, d in enumerate(context_docs)
        ])

        if strategy == "chain_of_thought":
            prompt = self._cot_prompt(query, context_text)
        elif strategy == "citation":
            prompt = self._citation_prompt(query, context_text)
        else:
            prompt = self._direct_prompt(query, context_text)

        if self.llm_caller:
            try:
                result = await self.llm_caller(prompt)
                content = result.get("content", "") if isinstance(result, dict) else str(result)
                return {
                    "answer": content,
                    "strategy": strategy,
                    "sources_used": len(context_docs),
                    "model": result.get("model", "unknown"),
                }
            except Exception as e:
                log.error(f"[RAG GENERATOR] LLM error: {e}")

        return {
            "answer": f"Based on {len(context_docs)} sources: {context_text[:500]}",
            "strategy": strategy,
            "sources_used": len(context_docs),
            "model": "fallback",
        }

    def _direct_prompt(self, query: str, context: str) -> str:
        return (
            f"Based on the following context, answer the question accurately.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n\n"
            f"Answer:"
        )

    def _cot_prompt(self, query: str, context: str) -> str:
        return (
            f"Based on the following context, think step by step before answering.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n\n"
            f"Step-by-step reasoning:\n1. "
        )

    def _citation_prompt(self, query: str, context: str) -> str:
        return (
            f"Based on the following context, answer the question and cite your sources.\n\n"
            f"Context:\n{context}\n\n"
            f"Question: {query}\n\n"
            f"Answer with citations [Source N]:"
        )
