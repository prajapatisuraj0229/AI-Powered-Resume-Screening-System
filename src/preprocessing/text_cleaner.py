"""Text normalization and resume section splitting."""

from __future__ import annotations

import re
import unicodedata
from typing import Dict

# Canonical section names mapped to common heading patterns
SECTION_PATTERNS: dict[str, re.Pattern[str]] = {
    "summary": re.compile(
        r"^(?:professional\s+)?(?:summary|profile|objective|about\s+me|overview)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "skills": re.compile(
        r"^(?:technical\s+)?(?:skills|core\s+competencies|technologies|tech\s+stack|tools(?:\s+&\s+technologies)?)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "experience": re.compile(
        r"^(?:work\s+|professional\s+|relevant\s+)?(?:experience|employment(?:\s+history)?|career\s+history)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "projects": re.compile(
        r"^(?:selected\s+|key\s+|personal\s+|academic\s+)?(?:projects|portfolio)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "education": re.compile(
        r"^(?:education|academic\s+background|qualifications)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "certifications": re.compile(
        r"^(?:certifications?|licenses?(?:\s*&\s*certifications?)?|credentials)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "publications": re.compile(
        r"^(?:publications?|research|patents?)\s*:?\s*$",
        re.IGNORECASE,
    ),
    "awards": re.compile(
        r"^(?:awards?|honors?|achievements?)\s*:?\s*$",
        re.IGNORECASE,
    ),
}


def clean_text(text: str) -> str:
    """Normalize unicode, control chars, bullet symbols, and whitespace."""
    if not text:
        return ""
    normalized = unicodedata.normalize("NFKC", text)
    # Remove null bytes and non-printable control characters except newline/tab
    normalized = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", normalized)
    # Normalize CRLF / CR
    normalized = normalized.replace("\r\n", "\n").replace("\r", "\n")
    # Standardize common bullet characters
    normalized = re.sub(r"[•▪◦●■◆►▸]", "- ", normalized)
    # Collapse repeated spaces/tabs on each line while preserving line breaks
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in normalized.split("\n")]
    # Collapse 3+ blank lines to 2
    joined = "\n".join(lines)
    joined = re.sub(r"\n{3,}", "\n\n", joined)
    return joined.strip()


def normalize_for_matching(text: str) -> str:
    """Lowercase normalized representation for TF-IDF and lexical matching."""
    cleaned = clean_text(text).lower()
    # Keep programming symbols like +, #, ., / inside tokens (e.g., c++, c#, node.js, ci/cd)
    cleaned = re.sub(r"[^a-z0-9+#./\-_\s]", " ", cleaned)
    cleaned = re.sub(r"\s+", " ", cleaned)
    return cleaned.strip()


def extract_sections(text: str) -> Dict[str, str]:
    """Split a resume into canonical sections based on line-level headings."""
    cleaned = clean_text(text)
    if not cleaned:
        return {}

    sections: Dict[str, list[str]] = {"header": []}
    current_section = "header"

    for line in cleaned.split("\n"):
        stripped = line.strip()
        if not stripped:
            if sections[current_section] and sections[current_section][-1] != "":
                sections[current_section].append("")
            continue

        matched_heading = None
        if len(stripped) <= 50:
            candidate_heading = stripped.strip("=_-*# ")
            for section_name, pattern in SECTION_PATTERNS.items():
                if pattern.match(candidate_heading):
                    matched_heading = section_name
                    break

        if matched_heading:
            current_section = matched_heading
            sections.setdefault(current_section, [])
        else:
            sections.setdefault(current_section, []).append(stripped)

    result: Dict[str, str] = {}
    for name, lines in sections.items():
        body = "\n".join(lines).strip()
        if body:
            result[name] = body
    return result
