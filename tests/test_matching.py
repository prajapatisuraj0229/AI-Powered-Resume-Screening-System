"""Tests for TF-IDF, semantic similarity, hybrid scoring, and skill gaps."""

from __future__ import annotations

from src.embeddings.tfidf_embedder import tfidf_cosine_similarity
from src.matching.hybrid_matcher import match_batch, match_resume_to_jd
from src.nlp.info_extractor import build_resume_profile
from src.nlp.jd_analyzer import analyze_job_description
from src.parsers.document_parser import parse_resume_text
from src.schemas.models import HybridWeights


def test_tfidf_similarity_bounds_and_ordering():
    a = "Python FastAPI LangGraph FAISS NLP machine learning"
    b = "Python FastAPI NLP machine learning FAISS"
    c = "Accounting payroll auditing general ledger"
    sim_ab = tfidf_cosine_similarity(a, b)
    sim_ac = tfidf_cosine_similarity(a, c)
    assert 0.0 <= sim_ac < sim_ab <= 1.0


def test_hybrid_matching_ranks_strong_above_weak(
    sample_jd_text: str,
    strong_resume_text: str,
    weak_resume_text: str,
    fast_embedder,
):
    jd = analyze_job_description(sample_jd_text)
    strong = build_resume_profile(parse_resume_text(strong_resume_text, "strong.txt"))
    weak = build_resume_profile(parse_resume_text(weak_resume_text, "weak.txt"))

    batch = match_batch([weak, strong], jd, embedder=fast_embedder)
    assert batch.results[0].filename == "strong.txt"
    assert batch.results[0].scores.hybrid_relevance_score > batch.results[1].scores.hybrid_relevance_score
    assert batch.results[0].human_review_required is True
    assert "NOT an official ATS score" in batch.disclaimer
    assert len(batch.results[0].evidence) >= 1
    assert "PyTorch" in batch.results[1].skill_gap.missing_required_skills


def test_custom_weights_normalized(sample_jd_text: str, strong_resume_text: str, fast_embedder):
    jd = analyze_job_description(sample_jd_text)
    strong = build_resume_profile(parse_resume_text(strong_resume_text, "strong.txt"))
    weights = HybridWeights(semantic=0.0, required_skills=1.0, evidence=0.0)
    res = match_resume_to_jd(strong, jd, weights=weights, embedder=fast_embedder)
    assert abs(res.scores.hybrid_relevance_score - res.scores.required_skill_coverage) < 1e-3
