"""Technical skill, soft skill, and job-related keyword extraction."""

from __future__ import annotations

import re
from collections import Counter
from typing import Dict, List, Optional, Tuple

from src.nlp.skill_taxonomy import SkillTaxonomy, load_taxonomy

_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "by", "for", "from", "has", "have",
    "in", "is", "it", "of", "on", "or", "that", "the", "this", "to", "was", "were",
    "will", "with", "we", "you", "your", "our", "their", "they", "them", "been",
    "being", "also", "more", "most", "such", "into", "over", "under", "about",
    "using", "used", "use", "work", "worked", "working", "team", "teams", "role",
    "years", "year", "experience", "experienced", "strong", "ability", "including",
    "across", "within", "through", "building", "built", "developed", "developing",
    "created", "designed", "managed", "led", "based", "well", "must", "should",
    "would", "could", "can", "may", "not", "all", "any", "each", "both", "other",
    "redacted", "name", "email", "phone", "address", "demographic", "profile", "url",
    "postal", "id", "synthetic", "demo", "resume", "candidate",
}


def extract_skills(
    text: str,
    taxonomy: Optional[SkillTaxonomy] = None,
) -> Tuple[List[str], List[str], Dict[str, List[str]]]:
    """Extract canonical technical skills, soft skills, and category mapping.

    Returns:
        Tuple of (technical_skills, soft_skills, skills_by_category).
    """
    if not text:
        return [], [], {}

    tax = taxonomy or load_taxonomy()
    tech_skills: List[str] = []
    by_category: Dict[str, List[str]] = {}

    for canonical, (category, patterns) in tax.tech_patterns.items():
        if any(p.search(text) for p in patterns):
            tech_skills.append(canonical)
            by_category.setdefault(category, []).append(canonical)

    soft_skills: List[str] = []
    for canonical, patterns in tax.soft_patterns.items():
        if any(p.search(text) for p in patterns):
            soft_skills.append(canonical)

    tech_skills.sort()
    soft_skills.sort()
    for cat in by_category:
        by_category[cat].sort()

    return tech_skills, soft_skills, by_category


def extract_keywords(text: str, top_k: int = 20) -> List[str]:
    """Extract top domain-relevant unigram/token keywords using frequency filtering."""
    if not text:
        return []
    tokens = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.\-]{1,28}\b", text.lower())
    filtered = [
        tok.strip(".-")
        for tok in tokens
        if len(tok.strip(".-")) >= 2
        and tok.strip(".-") not in _STOPWORDS
        and not tok.startswith("redacted")
    ]
    counts = Counter(filtered)
    return [word for word, _ in counts.most_common(top_k)]
