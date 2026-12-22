"""Evidence excerpt retrieval linking JD requirements to resume sections."""

from __future__ import annotations

import re
from typing import List

from src.embeddings.tfidf_embedder import tfidf_cosine_similarity
from src.nlp.skill_taxonomy import load_taxonomy
from src.schemas.models import EvidenceItem, JobDescriptionProfile, ResumeProfile


def _split_candidate_snippets(resume: ResumeProfile) -> list[tuple[str, str]]:
    """Split resume sections into readable evidence snippets."""
    snippets: list[tuple[str, str]] = []
    priority_order = ["experience", "projects", "skills", "certifications", "education", "summary", "publications"]
    seen_sections = set()

    for section in priority_order:
        body = resume.sections.get(section, "")
        if not body:
            continue
        seen_sections.add(section)
        for line in body.split("\n"):
            clean = line.lstrip("-* ").strip()
            if len(clean) >= 12:
                snippets.append((section, clean[:320]))

    for section, body in resume.sections.items():
        if section in seen_sections or section == "header" or not body:
            continue
        for line in body.split("\n"):
            clean = line.lstrip("-* ").strip()
            if len(clean) >= 12:
                snippets.append((section, clean[:320]))

    if not snippets and resume.scoring_text:
        for line in resume.scoring_text.split("\n"):
            clean = line.lstrip("-* ").strip()
            if len(clean) >= 12:
                snippets.append(("body", clean[:320]))
    return snippets


def find_evidence(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
    max_items: int = 12,
) -> tuple[List[EvidenceItem], float]:
    """Find best resume excerpts supporting JD skills and qualifications.

    Returns:
        Tuple of (evidence_items, aggregate_evidence_score in [0, 1]).
    """
    snippets = _split_candidate_snippets(resume)
    if not snippets:
        return [], 0.0

    taxonomy = load_taxonomy()
    items: List[EvidenceItem] = []

    target_skills = jd.required_skills or jd.all_skills
    covered_targets = 0

    for skill in target_skills[:12]:
        entry = taxonomy.tech_patterns.get(skill)
        patterns = entry[1] if entry else [re.compile(re.escape(skill), re.IGNORECASE)]
        best_snippet = None
        best_section = ""
        best_score = 0.0

        for section, snippet in snippets:
            if any(p.search(snippet) for p in patterns):
                # Prefer experience/projects evidence over plain skills list
                bonus = 0.95 if section in {"experience", "projects"} else 0.78 if section == "certifications" else 0.65
                if bonus > best_score:
                    best_score = bonus
                    best_snippet = snippet
                    best_section = section

        if best_snippet:
            covered_targets += 1
            items.append(
                EvidenceItem(
                    requirement=skill,
                    section=best_section,
                    excerpt=best_snippet,
                    relevance_score=round(best_score, 4),
                    match_type="exact_skill",
                )
            )

    # Match top qualification/responsibility lines semantically via TF-IDF overlap
    for qual in (jd.qualifications + jd.responsibilities)[:5]:
        best_snippet = None
        best_section = ""
        best_sim = 0.0
        for section, snippet in snippets:
            if section == "skills":
                continue
            sim = tfidf_cosine_similarity(qual, snippet)
            if sim > best_sim:
                best_sim = sim
                best_snippet = snippet
                best_section = section
        if best_snippet and best_sim >= 0.16:
            items.append(
                EvidenceItem(
                    requirement=qual[:140],
                    section=best_section,
                    excerpt=best_snippet,
                    relevance_score=round(min(1.0, best_sim * 1.6), 4),
                    match_type="semantic_evidence",
                )
            )

    items.sort(key=lambda x: x.relevance_score, reverse=True)
    items = items[:max_items]

    if target_skills:
        skill_evidence_ratio = covered_targets / max(len(target_skills[:12]), 1)
    else:
        skill_evidence_ratio = 0.0

    # Reward having concrete experience/project evidence
    exp_items = [e for e in items if e.section in {"experience", "projects"}]
    depth_score = min(1.0, len(exp_items) / 4.0) if exp_items else (0.3 if items else 0.0)
    evidence_score = max(0.0, min(1.0, 0.65 * skill_evidence_ratio + 0.35 * depth_score))
    return items, round(evidence_score, 4)
