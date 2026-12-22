"""Fairness-aware PII redaction so personal identifiers do not influence scoring."""

from __future__ import annotations

import re
from typing import Tuple

_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PHONE_RE = re.compile(
    r"(?:(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{2,4}\)?[\s.-]?)\d{3,4}[\s.-]?\d{3,4})"
)
_URL_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:linkedin\.com|github\.com|gitlab\.com|twitter\.com|x\.com)/[^\s,;)]+",
    re.IGNORECASE,
)
_ADDRESS_LINE_RE = re.compile(
    r"(?im)^\s*(?:address|location|residence|street|home\s+address)\s*:.*$"
)
_DEMOGRAPHIC_LINE_RE = re.compile(
    r"(?im)^\s*(?:date\s+of\s+birth|dob|age|gender|sex|marital\s+status|nationality|religion|ethnicity|race|caste|photo|photograph)\s*:.*$"
)
_NAME_LABEL_RE = re.compile(r"(?im)^\s*(?:name|full\s+name|candidate\s+name)\s*:.*$")
_ZIP_RE = re.compile(r"\b(?:PIN|ZIP|Postal\s+Code)\s*:?\s*\d{4,10}\b", re.IGNORECASE)
_ID_NUMBER_RE = re.compile(r"\b(?:SSN|Passport|PAN|Aadhaar)\s*(?:No\.?|Number|#)?\s*:?\s*[A-Z0-9-]{6,20}\b", re.IGNORECASE)


def redact_pii(text: str, strip_header_first_line: bool = True) -> Tuple[str, int]:
    """Redact personal identifiers and demographic attributes before scoring.

    Returns:
        Tuple of (redacted_text, redaction_count).
    """
    if not text:
        return "", 0

    count = 0
    redacted = text

    patterns = [
        (_EMAIL_RE, "[REDACTED_EMAIL]"),
        (_URL_RE, "[REDACTED_PROFILE_URL]"),
        (_DEMOGRAPHIC_LINE_RE, "[REDACTED_DEMOGRAPHIC]"),
        (_ADDRESS_LINE_RE, "[REDACTED_ADDRESS]"),
        (_NAME_LABEL_RE, "[REDACTED_NAME]"),
        (_ZIP_RE, "[REDACTED_POSTAL]"),
        (_ID_NUMBER_RE, "[REDACTED_ID]"),
        (_PHONE_RE, "[REDACTED_PHONE]"),
    ]

    for pattern, replacement in patterns:
        redacted, n = pattern.subn(replacement, redacted)
        count += n

    # Optionally redact the top standalone name line if it looks like a short person name
    # (2-4 alphabetic tokens, no common job/section keywords)
    if strip_header_first_line:
        lines = redacted.split("\n")
        if lines:
            first = lines[0].strip()
            non_name_keywords = {
                "engineer", "developer", "scientist", "analyst", "manager",
                "architect", "consultant", "resume", "curriculum", "vitae",
                "summary", "experience", "skills", "education", "profile",
                "synthetic", "demo", "sample", "specialist", "lead", "senior",
                "junior", "intern", "director", "scientist",
            }
            tokens = first.split()
            if (
                2 <= len(tokens) <= 4
                and all(t.replace(".", "").isalpha() for t in tokens)
                and not any(t.lower() in non_name_keywords for t in tokens)
                and "[REDACTED" not in first
            ):
                lines[0] = "[REDACTED_NAME]"
                count += 1
                redacted = "\n".join(lines)

    return redacted, count
