"""TF-IDF vectorization and cosine similarity."""

from __future__ import annotations

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from src.preprocessing.text_cleaner import normalize_for_matching


def tfidf_cosine_similarity(text_a: str, text_b: str) -> float:
    """Compute TF-IDF cosine similarity in [0.0, 1.0] between two texts."""
    norm_a = normalize_for_matching(text_a)
    norm_b = normalize_for_matching(text_b)
    if not norm_a or not norm_b:
        return 0.0

    vectorizer = TfidfVectorizer(
        ngram_range=(1, 2),
        stop_words="english",
        token_pattern=r"(?u)\b[a-zA-Z0-9+#._/\-]{2,}\b",
        sublinear_tf=True,
    )
    try:
        matrix = vectorizer.fit_transform([norm_a, norm_b])
    except ValueError:
        return 0.0

    score = float(cosine_similarity(matrix[0:1], matrix[1:2])[0][0])
    return max(0.0, min(1.0, score))
