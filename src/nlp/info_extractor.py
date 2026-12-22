"""Structured professional information extractor for resumes."""

from __future__ import annotations

import re
from typing import List, Optional

from src.nlp.skill_extractor import extract_keywords, extract_skills
from src.nlp.skill_taxonomy import SkillTaxonomy
from src.preprocessing.pii_redactor import redact_pii
from src.schemas.models import ParsedDocument, ResumeProfile

_YEARS_EXP_RE = re.compile(
    r"\b(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:hands-on\s+|professional\s+|industry\s+|relevant\s+)?experience\b",
    re.IGNORECASE,
)
_DATE_RANGE_RE = re.compile(
    r"\b(20\d{2}|19\d{2})\s*(?:-|–|—|to)\s*(20\d{2}|19\d{2}|present|current)\b",
    re.IGNORECASE,
)


def _split_entries(section_text: str, max_items: int = 12) -> List[str]:
    if not section_text:
        return []
    lines = [line.lstrip("-* ").strip() for line in section_text.split("\n")]
    entries = [line for line in lines if len(line) >= 8]
    return entries[:max_items]


def _estimate_years_experience(text: str, experience_text: str) -> Optional[float]:
    explicit = [float(m.group(1)) for m in _YEARS_EXP_RE.finditer(text)]
    explicit = [y for y in explicit if 0 <= y <= 50]
    if explicit:
        return max(explicit)

    source = experience_text or text
    ranges = _DATE_RANGE_RE.findall(source)
    if not ranges:
        return None
    spans: list[tuple[int, int]] = []
    for start_s, end_s in ranges:
        start = int(start_s)
        end = 2026 if end_s.lower() in {"present", "current"} else int(end_s)
        if 1980 <= start <= end <= 2027:
            spans.append((start, end))
    if not spans:
        return None

    # Merge overlapping year spans to avoid double counting
    spans.sort()
    merged = [spans[0]]
    for start, end in spans[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    total = sum(end - start for start, end in merged)
    return float(max(total, 0)) if total > 0 else None


def build_resume_profile(
    parsed_doc: ParsedDocument,
    taxonomy: Optional[SkillTaxonomy] = None,
) -> ResumeProfile:
    """Build a fairness-aware ResumeProfile from a ParsedDocument.

    Uses PII-redacted text exclusively for skill extraction and scoring_text so
    personal identifiers cannot influence downstream matching scores.
    """
    redacted_text, redaction_count = redact_pii(parsed_doc.cleaned_text)
    sections = parsed_doc.sections

    tech_skills, soft_skills, skills_by_cat = extract_skills(redacted_text, taxonomy=taxonomy)
    keywords = extract_keywords(redacted_text, top_k=20)

    exp_text = sections.get("experience", "")
    proj_text = sections.get("projects", "")
    edu_text = sections.get("education", "")
    cert_text = sections.get("certifications", "")

    experience_entries = _split_entries(exp_text, max_items=15)
    projects = _split_entries(proj_text, max_items=10)
    education = _split_entries(edu_text, max_items=8)
    certifications = _split_entries(cert_text, max_items=8)

    est_years = _estimate_years_experience(redacted_text, exp_text)

    # Compose job-relevant scoring text excluding header/personal identifiers
    scoring_parts = [
        sections.get("summary", ""),
        sections.get("skills", ""),
        exp_text,
        proj_text,
        edu_text,
        cert_text,
        sections.get("publications", ""),
    ]
    scoring_text = "\n\n".join(p.strip() for p in scoring_parts if p and p.strip())
    if not scoring_text:
        scoring_text = redacted_text

    return ResumeProfile(
        doc_id=parsed_doc.doc_id,
        filename=parsed_doc.filename,
        file_type=parsed_doc.file_type,
        word_count=parsed_doc.word_count,
        technical_skills=tech_skills,
        soft_skills=soft_skills,
        skills_by_category=skills_by_cat,
        experience_entries=experience_entries,
        estimated_years_experience=est_years,
        projects=projects,
        education=education,
        certifications=certifications,
        keywords=keywords,
        sections=sections,
        scoring_text=scoring_text,
        pii_redaction_count=redaction_count,
        injection_report=parsed_doc.injection_report,
    )
