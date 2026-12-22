"""Job description analyzer separating required vs preferred skills and criteria."""

from __future__ import annotations

import re
import uuid
from typing import Dict, List, Optional

from src.nlp.skill_extractor import extract_keywords, extract_skills
from src.nlp.skill_taxonomy import SkillTaxonomy
from src.preprocessing.sanitizer import inspect_prompt_injection
from src.preprocessing.text_cleaner import clean_text
from src.schemas.models import JobDescriptionProfile

_REQUIRED_HEADING_RE = re.compile(
    r"^(?:required(?:\s+skills|\s+qualifications)?|requirements|must[-\s]?haves?|minimum\s+qualifications|qualifications)\s*:?\s*$",
    re.IGNORECASE,
)
_PREFERRED_HEADING_RE = re.compile(
    r"^(?:preferred(?:\s+skills|\s+qualifications)?|nice[-\s]?to[-\s]?haves?|bonus(?:\s+skills)?|plus|desired)\s*:?\s*$",
    re.IGNORECASE,
)
_RESP_HEADING_RE = re.compile(
    r"^(?:responsibilities|key\s+responsibilities|what\s+you(?:'|’)?ll\s+do|role\s+overview|duties)\s*:?\s*$",
    re.IGNORECASE,
)
_MIN_YEARS_RE = re.compile(
    r"\b(\d{1,2})\s*\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|relevant|professional|hands-on)\b",
    re.IGNORECASE,
)


def _infer_title(cleaned: str, explicit_title: Optional[str]) -> str:
    if explicit_title and explicit_title.strip():
        return explicit_title.strip()
    for line in cleaned.split("\n"):
        stripped = line.strip()
        if 3 <= len(stripped) <= 90:
            lower = stripped.lower()
            if lower.startswith(("job title:", "role:", "position:")):
                return stripped.split(":", 1)[1].strip() or "Untitled Role"
            return stripped
    return "Untitled Role"


def analyze_job_description(
    text: str,
    title: Optional[str] = None,
    taxonomy: Optional[SkillTaxonomy] = None,
) -> JobDescriptionProfile:
    """Extract structured requirements, required/preferred skills, and responsibilities."""
    cleaned = clean_text(text or "")
    jd_id = f"jd_{uuid.uuid4().hex[:10]}"
    inferred_title = _infer_title(cleaned, title)
    injection_report = inspect_prompt_injection(cleaned)

    required_lines: List[str] = []
    preferred_lines: List[str] = []
    resp_lines: List[str] = []
    other_lines: List[str] = []

    current_bucket = "other"
    for line in cleaned.split("\n"):
        stripped = line.strip()
        if not stripped:
            continue
        heading = stripped.strip("=_-*# ")
        if len(heading) <= 50 and _REQUIRED_HEADING_RE.match(heading):
            current_bucket = "required"
            continue
        if len(heading) <= 50 and _PREFERRED_HEADING_RE.match(heading):
            current_bucket = "preferred"
            continue
        if len(heading) <= 50 and _RESP_HEADING_RE.match(heading):
            current_bucket = "responsibilities"
            continue

        item = stripped.lstrip("-* ").strip()
        if current_bucket == "required":
            required_lines.append(item)
        elif current_bucket == "preferred":
            preferred_lines.append(item)
        elif current_bucket == "responsibilities":
            resp_lines.append(item)
        else:
            other_lines.append(item)

    all_skills, _, skills_by_cat = extract_skills(cleaned, taxonomy=taxonomy)

    if required_lines:
        req_text = "\n".join(required_lines + other_lines)
        req_skills, _, _ = extract_skills("\n".join(required_lines), taxonomy=taxonomy)
        # Include clearly required skills mentioned in responsibilities/overview only if no preferred conflict
        pref_skills, _, _ = extract_skills("\n".join(preferred_lines), taxonomy=taxonomy)
        pref_set = set(pref_skills)
        # Also pull any extra skills from general text that aren't solely preferred
        extra_skills, _, _ = extract_skills(req_text, taxonomy=taxonomy)
        required_skills = sorted(set(req_skills) | (set(extra_skills) - pref_set))
        preferred_skills = sorted(pref_set - set(required_skills))
    else:
        pref_skills, _, _ = extract_skills("\n".join(preferred_lines), taxonomy=taxonomy)
        pref_set = set(pref_skills)
        required_skills = sorted(set(all_skills) - pref_set)
        preferred_skills = sorted(pref_set)

    # Extract minimum years experience
    years_matches = [float(m.group(1)) for m in _MIN_YEARS_RE.finditer(cleaned)]
    min_years = min(years_matches) if years_matches else None

    keywords = extract_keywords(cleaned, top_k=25)
    qualifications = [line for line in (required_lines + preferred_lines) if len(line) >= 8][:15]
    responsibilities = [line for line in resp_lines if len(line) >= 8][:15]

    return JobDescriptionProfile(
        jd_id=jd_id,
        title=inferred_title,
        raw_word_count=len(cleaned.split()),
        required_skills=required_skills,
        preferred_skills=preferred_skills,
        all_skills=all_skills,
        skills_by_category=skills_by_cat,
        qualifications=qualifications,
        responsibilities=responsibilities,
        min_years_experience=min_years,
        keywords=keywords,
        scoring_text=cleaned,
        injection_report=injection_report,
    )
