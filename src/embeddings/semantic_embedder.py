"""Sentence Transformer embeddings (all-MiniLM-L6-v2) with graceful fallback."""

from __future__ import annotations

from functools import lru_cache
from typing import List, Optional

import numpy as np

from src.config import get_settings
from src.embeddings.tfidf_embedder import tfidf_cosine_similarity
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class SemanticEmbedder:
    """Wraps a local Sentence Transformer model with TF-IDF fallback if unavailable.

    Model: sentence-transformers/all-MiniLM-L6-v2 (Apache-2.0 license, 384-dim).
    """

    def __init__(self, model_name: Optional[str] = None, enabled: Optional[bool] = None) -> None:
        settings = get_settings()
        self.model_name = model_name or settings.embedding_model_name
        self.enabled = settings.enable_semantic_embeddings if enabled is None else enabled
        self._model = None
        self._load_attempted = False
        self._backend_name = "tfidf_fallback"

    def _ensure_loaded(self) -> bool:
        if not self.enabled:
            self._backend_name = "tfidf_fallback (disabled)"
            return False
        if self._load_attempted:
            return self._model is not None

        self._load_attempted = True
        try:
            from sentence_transformers import SentenceTransformer

            self._model = SentenceTransformer(self.model_name)
            self._backend_name = self.model_name
            logger.info("Loaded SentenceTransformer model=%s", self.model_name)
            return True
        except Exception as exc:
            logger.warning(
                "SentenceTransformer '%s' unavailable (%s). Using TF-IDF fallback.",
                self.model_name,
                type(exc).__name__,
            )
            self._model = None
            self._backend_name = "tfidf_fallback"
            return False

    @property
    def is_dense_available(self) -> bool:
        return self._ensure_loaded()

    @property
    def backend_name(self) -> str:
        self._ensure_loaded()
        return self._backend_name

    def encode(self, texts: List[str]) -> Optional[np.ndarray]:
        """Encode a list of texts into L2-normalized float32 embeddings."""
        if not texts or not self._ensure_loaded():
            return None
        embeddings = self._model.encode(  # type: ignore[union-attr]
            texts,
            normalize_embeddings=True,
            show_progress_bar=False,
        )
        return np.asarray(embeddings, dtype=np.float32)

    def similarity(self, text_a: str, text_b: str) -> tuple[float, str]:
        """Compute semantic cosine similarity in [0.0, 1.0] and return backend label."""
        if not text_a.strip() or not text_b.strip():
            return 0.0, self.backend_name

        vecs = self.encode([text_a, text_b])
        if vecs is None:
            return tfidf_cosine_similarity(text_a, text_b), self._backend_name

        # Embeddings are L2-normalized, so dot product == cosine similarity
        raw = float(np.dot(vecs[0], vecs[1]))
        clamped = max(0.0, min(1.0, raw))
        return clamped, self._backend_name


@lru_cache(maxsize=1)
def get_semantic_embedder() -> SemanticEmbedder:
    """Return singleton SemanticEmbedder instance."""
    return SemanticEmbedder()
