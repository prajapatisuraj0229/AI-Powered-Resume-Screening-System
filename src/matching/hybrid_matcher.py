"""Configurable hybrid semantic matching engine."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

from src.config import get_settings
from src.embeddings.semantic_embedder import SemanticEmbedder, get_semantic_embedder
from src.embeddings.tfidf_embedder import tfidf_cosine_similarity
from src.matching.evidence_finder import find_evidence
from src.matching.improvement_advisor import build_skill_gap_analysis
from src.schemas.models import (
    BatchMatchResult,
    CandidateMatchResult,
    HybridWeights,
    JobDescriptionProfile,
    RELEVANCE_DISCLAIMER,
    ResumeProfile,
    ScoreBreakdown,
)


def _generate_deterministic_explanation(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
    scores: ScoreBreakdown,
    skill_gap_matched: List[str],
    skill_gap_missing: List[str],
    evidence_count: int,
) -> str:
    """Create a transparent, evidence-grounded explanation without any LLM API."""
    parts = [
        f"Estimated relevance for '{jd.title}' is {scores.hybrid_relevance_percent:.1f}% "
        f"(semantic={scores.semantic_cosine:.2f} via {scores.embedding_backend}, "
        f"TF-IDF={scores.tfidf_cosine:.2f}, "
        f"required skills={scores.required_skill_coverage * 100:.0f}%, "
        f"evidence={scores.evidence_score * 100:.0f}%)."
    ]
    if skill_gap_matched:
        parts.append(
            f"Matched required skills ({len(skill_gap_matched)}): {', '.join(skill_gap_matched[:8])}."
        )
    else:
        parts.append("No required skills from the taxonomy matched explicitly.")
    if skill_gap_missing:
        parts.append(
            f"Missing or unmentioned required skills ({len(skill_gap_missing)}): "
            f"{', '.join(skill_gap_missing[:8])}."
        )
    parts.append(
        f"Retrieved {evidence_count} supporting excerpt(s) from the resume. "
        "Human review is required before making any interview or hiring decision."
    )
    return " ".join(parts)


def match_resume_to_jd(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
    weights: Optional[HybridWeights] = None,
    embedder: Optional[SemanticEmbedder] = None,
) -> CandidateMatchResult:
    """Evaluate a single ResumeProfile against a JobDescriptionProfile."""
    settings = get_settings()
    if weights is None:
        w = HybridWeights(
            semantic=settings.weight_semantic,
            required_skills=settings.weight_required_skills,
            evidence=settings.weight_evidence,
        ).normalized()
    else:
        w = weights.normalized()

    emb = embedder or get_semantic_embedder()

    tfidf_sim = tfidf_cosine_similarity(resume.scoring_text, jd.scoring_text)
    semantic_sim, backend = emb.similarity(resume.scoring_text, jd.scoring_text)

    skill_gap = build_skill_gap_analysis(resume, jd)
    evidence, evidence_score = find_evidence(resume, jd)

    if jd.required_skills:
        req_cov = len(skill_gap.matched_required_skills) / len(jd.required_skills)
    else:
        req_cov = semantic_sim

    if jd.preferred_skills:
        pref_cov = len(skill_gap.matched_preferred_skills) / len(jd.preferred_skills)
    else:
        pref_cov = 0.0

    hybrid = (
        w.semantic * semantic_sim
        + w.required_skills * req_cov
        + w.evidence * evidence_score
    )
    hybrid = max(0.0, min(1.0, hybrid))

    scores = ScoreBreakdown(
        tfidf_cosine=round(tfidf_sim, 4),
        semantic_cosine=round(semantic_sim, 4),
        embedding_backend=backend,
        required_skill_coverage=round(req_cov, 4),
        preferred_skill_coverage=round(pref_cov, 4),
        evidence_score=round(evidence_score, 4),
        hybrid_relevance_score=round(hybrid, 4),
        hybrid_relevance_percent=round(hybrid * 100.0, 2),
        weights_used=w,
    )

    review_flags: List[str] = []
    if resume.injection_report.detected:
        review_flags.append(
            f"Prompt injection pattern(s) detected ({resume.injection_report.risk_level} risk)"
        )
    if jd.injection_report.detected:
        review_flags.append(
            f"Job description contains suspicious pattern(s) ({jd.injection_report.risk_level} risk)"
        )
    if resume.word_count < 40:
        review_flags.append("Very short resume text — verify document extraction manually")
    if not jd.required_skills:
        review_flags.append("No taxonomy skills detected in JD — rely more on semantic review")

    explanation = _generate_deterministic_explanation(
        resume=resume,
        jd=jd,
        scores=scores,
        skill_gap_matched=skill_gap.matched_required_skills,
        skill_gap_missing=skill_gap.missing_required_skills,
        evidence_count=len(evidence),
    )

    return CandidateMatchResult(
        doc_id=resume.doc_id,
        filename=resume.filename,
        jd_id=jd.jd_id,
        jd_title=jd.title,
        scores=scores,
        skill_gap=skill_gap,
        evidence=evidence,
        explanation=explanation,
        explanation_source="deterministic_nlp",
        human_review_required=True,
        review_flags=review_flags,
        disclaimer=RELEVANCE_DISCLAIMER,
        resume_profile=resume,
    )


def match_batch(
    resumes: List[ResumeProfile],
    jd: JobDescriptionProfile,
    weights: Optional[HybridWeights] = None,
    embedder: Optional[SemanticEmbedder] = None,
    skipped_files: Optional[List[Dict[str, str]]] = None,
) -> BatchMatchResult:
    """Compare multiple resumes against one job description for human review."""
    emb = embedder or get_semantic_embedder()
    results = [match_resume_to_jd(r, jd, weights=weights, embedder=emb) for r in resumes]
    results.sort(key=lambda item: item.scores.hybrid_relevance_score, reverse=True)
    return BatchMatchResult(
        jd_profile=jd,
        results=results,
        skipped_files=skipped_files or [],
        human_review_required=True,
        disclaimer=RELEVANCE_DISCLAIMER,
    )
