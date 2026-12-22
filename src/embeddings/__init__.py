"""Embedding backends: TF-IDF cosine similarity and Sentence Transformers."""

from .semantic_embedder import SemanticEmbedder, get_semantic_embedder
from .tfidf_embedder import tfidf_cosine_similarity

__all__ = [
    "SemanticEmbedder",
    "get_semantic_embedder",
    "tfidf_cosine_similarity",
]
