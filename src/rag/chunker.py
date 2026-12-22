"""Section-aware resume document chunker for RAG indexing."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List

from src.schemas.models import ParsedDocument


@dataclass
class ResumeChunk:
    chunk_id: str
    doc_id: str
    section: str
    text: str


def chunk_resume(
    parsed_doc: ParsedDocument,
    max_words: int = 120,
    overlap_words: int = 25,
) -> List[ResumeChunk]:
    """Chunk a PII-redacted resume by section with bounded word overlap."""
    sections: Dict[str, str] = parsed_doc.sections or {"body": parsed_doc.redacted_text}
    chunks: List[ResumeChunk] = []
    idx = 0

    for section, body in sections.items():
        if section == "header":
            continue
        words = body.split()
        if not words:
            continue

        if len(words) <= max_words:
            idx += 1
            chunks.append(
                ResumeChunk(
                    chunk_id=f"{parsed_doc.doc_id}_c{idx}",
                    doc_id=parsed_doc.doc_id,
                    section=section,
                    text=" ".join(words),
                )
            )
            continue

        step = max(1, max_words - overlap_words)
        for start in range(0, len(words), step):
            slice_words = words[start : start + max_words]
            if len(slice_words) < 5:
                continue
            idx += 1
            chunks.append(
                ResumeChunk(
                    chunk_id=f"{parsed_doc.doc_id}_c{idx}",
                    doc_id=parsed_doc.doc_id,
                    section=section,
                    text=" ".join(slice_words),
                )
            )
            if start + max_words >= len(words):
                break

    if not chunks and parsed_doc.redacted_text.strip():
        chunks.append(
            ResumeChunk(
                chunk_id=f"{parsed_doc.doc_id}_c1",
                doc_id=parsed_doc.doc_id,
                section="body",
                text=parsed_doc.redacted_text[:1200],
            )
        )
    return chunks
