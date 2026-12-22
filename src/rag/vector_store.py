"""Session-isolated FAISS vector store with TF-IDF fallback."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional

import numpy as np

from src.embeddings.semantic_embedder import SemanticEmbedder, get_semantic_embedder
from src.embeddings.tfidf_embedder import tfidf_cosine_similarity
from src.rag.chunker import ResumeChunk
from src.schemas.models import RetrievedChunk


@dataclass
class _SessionDocIndex:
    doc_id: str
    chunks: List[ResumeChunk]
    faiss_index: Optional[object] = None
    embeddings: Optional[np.ndarray] = None
    uses_faiss: bool = False


@dataclass
class SessionVectorStore:
    """Keeps candidate vector indexes strictly isolated by session_id."""

    embedder: SemanticEmbedder = field(default_factory=get_semantic_embedder)
    _sessions: Dict[str, Dict[str, _SessionDocIndex]] = field(default_factory=dict)

    def add_document(self, session_id: str, doc_id: str, chunks: List[ResumeChunk]) -> int:
        """Index chunks inside the specified session namespace only."""
        if not session_id:
            raise ValueError("session_id is required for candidate data isolation.")

        texts = [f"[{c.section}] {c.text}" for c in chunks]
        vecs = self.embedder.encode(texts)
        entry = _SessionDocIndex(doc_id=doc_id, chunks=chunks)

        if vecs is not None and len(vecs) > 0:
            try:
                import faiss  # type: ignore

                dim = vecs.shape[1]
                index = faiss.IndexFlatIP(dim)
                index.add(np.ascontiguousarray(vecs, dtype=np.float32))
                entry.faiss_index = index
                entry.embeddings = vecs
                entry.uses_faiss = True
            except Exception:
                entry.faiss_index = None
                entry.embeddings = vecs
                entry.uses_faiss = False

        self._sessions.setdefault(session_id, {})[doc_id] = entry
        return len(chunks)

    def list_documents(self, session_id: str) -> List[str]:
        return list(self._sessions.get(session_id, {}).keys())

    def clear_session(self, session_id: str) -> None:
        self._sessions.pop(session_id, None)

    def search(
        self,
        session_id: str,
        query: str,
        doc_id: Optional[str] = None,
        top_k: int = 4,
    ) -> List[RetrievedChunk]:
        """Retrieve top_k matching chunks ONLY within the caller's session_id."""
        session_docs = self._sessions.get(session_id, {})
        if not session_docs:
            return []

        targets = [session_docs[doc_id]] if doc_id and doc_id in session_docs else list(session_docs.values())
        if not targets:
            return []

        results: List[RetrievedChunk] = []
        q_vec = self.embedder.encode([query])

        for entry in targets:
            if entry.uses_faiss and entry.faiss_index is not None and q_vec is not None:
                k = min(top_k, len(entry.chunks))
                scores, indices = entry.faiss_index.search(  # type: ignore[attr-defined]
                    np.ascontiguousarray(q_vec, dtype=np.float32), k
                )
                for score, idx in zip(scores[0], indices[0]):
                    if 0 <= idx < len(entry.chunks):
                        chunk = entry.chunks[idx]
                        results.append(
                            RetrievedChunk(
                                chunk_id=chunk.chunk_id,
                                doc_id=chunk.doc_id,
                                section=chunk.section,
                                text=chunk.text,
                                score=round(max(0.0, min(1.0, float(score))), 4),
                            )
                        )
            else:
                for chunk in entry.chunks:
                    sim = tfidf_cosine_similarity(query, chunk.text)
                    results.append(
                        RetrievedChunk(
                            chunk_id=chunk.chunk_id,
                            doc_id=chunk.doc_id,
                            section=chunk.section,
                            text=chunk.text,
                            score=round(sim, 4),
                        )
                    )

        results.sort(key=lambda c: c.score, reverse=True)
        return results[:top_k]
