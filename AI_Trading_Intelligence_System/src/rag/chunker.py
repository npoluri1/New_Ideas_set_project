"""
Document Chunker — Splits documents into optimal chunks for embedding and retrieval.
Supports fixed-size, sentence-based, semantic, and recursive chunking strategies.
"""
# AUTO-DOCUMENTATION: logical comments: src/rag/chunker.py
# Purpose: Explain the module's responsibility without changing runtime behavior.
# Execution guide: imports/configuration load first, declarations define reusable behavior, and entry points expose it.

import re
import logging
from typing import List, Dict, Any

log = logging.getLogger("chunker")


# Purpose: Define the class `DocumentChunker` and its public responsibility.
# Important: Preserve this boundary when changing callers, lifecycle order, or returned data.
class DocumentChunker:
    def __init__(self, chunk_size: int = 512, chunk_overlap: int = 50):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap

    def chunk_text(self, text: str, strategy: str = "recursive", metadata: Dict = None) -> List[Dict]:
        if strategy == "fixed":
            chunks = self._fixed_size(text)
        elif strategy == "sentence":
            chunks = self._sentence_based(text)
        elif strategy == "recursive":
            chunks = self._recursive(text)
        else:
            chunks = self._recursive(text)

        return [
            {
                "content": chunk,
                "index": i,
                "metadata": {**(metadata or {}), "chunk_index": i, "strategy": strategy},
            }
            for i, chunk in enumerate(chunks)
        ]

    def _fixed_size(self, text: str) -> List[str]:
        chunks = []
        for i in range(0, len(text), self.chunk_size - self.chunk_overlap):
            chunk = text[i:i + self.chunk_size]
            if chunk.strip():
                chunks.append(chunk.strip())
        return chunks

    def _sentence_based(self, text: str) -> List[str]:
        sentences = re.split(r'(?<=[.!?])\s+', text)
        chunks = []
        current = ""
        for sentence in sentences:
            if len(current) + len(sentence) > self.chunk_size and current:
                chunks.append(current.strip())
                overlap_text = current[-self.chunk_overlap:] if len(current) > self.chunk_overlap else current
                current = overlap_text + " " + sentence
            else:
                current = (current + " " + sentence).strip() if current else sentence
        if current.strip():
            chunks.append(current.strip())
        return chunks

    def _recursive(self, text: str) -> List[str]:
        separators = ["\n\n", "\n", ". ", " "]
        return self._recursive_split(text, separators)

    def _recursive_split(self, text: str, separators: List[str]) -> List[str]:
        if len(text) <= self.chunk_size:
            return [text.strip()] if text.strip() else []

        sep = separators[0] if separators else " "
        remaining_seps = separators[1:] if len(separators) > 1 else []

        parts = text.split(sep)
        chunks = []
        current = ""
        for part in parts:
            candidate = current + sep + part if current else part
            if len(candidate) > self.chunk_size:
                if current.strip():
                    if len(current) > self.chunk_size and remaining_seps:
                        chunks.extend(self._recursive_split(current, remaining_seps))
                    else:
                        chunks.append(current.strip())
                current = part
            else:
                current = candidate
        if current.strip():
            if len(current) > self.chunk_size and remaining_seps:
                chunks.extend(self._recursive_split(current, remaining_seps))
            else:
                chunks.append(current.strip())
        return chunks

    def chunk_document(self, content: str, doc_id: str = "", metadata: Dict = None) -> List[Dict]:
        return self.chunk_text(content, strategy="recursive", metadata={
            **(metadata or {}), "doc_id": doc_id,
        })
