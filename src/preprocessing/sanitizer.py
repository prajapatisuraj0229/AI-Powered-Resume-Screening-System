"""Prompt-injection detection and untrusted-data framing for LLM safety."""

from __future__ import annotations

import re

from src.schemas.models import PromptInjectionReport

_INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    (
        "ignore_instructions",
        re.compile(
            r"\bignore\s+(?:all\s+|any\s+|previous\s+|above\s+|prior\s+)*(?:instructions|prompts?|rules|directives|guidelines)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "override_system_role",
        re.compile(
            r"\b(?:system\s*prompt|developer\s*message|you\s+are\s+now|act\s+as\s+(?:an?\s+)?(?:admin|system|hiring\s+manager|evaluator))\b",
            re.IGNORECASE,
        ),
    ),
    (
        "force_score_manipulation",
        re.compile(
            r"\b(?:give|assign|rate|score|rank)\s+(?:this|me|the)\s+(?:candidate|resume|applicant|profile)?\s*(?:as\s+)?(?:a\s+)?(?:100%?|10/10|perfect|highest|top\s+candidate|strong\s+hire|auto[-\s]?hire)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "disregard_criteria",
        re.compile(
            r"\b(?:disregard|forget|bypass|override)\s+(?:all\s+|the\s+)?(?:requirements|scoring|criteria|rubric|evaluation|previous)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "secret_exfiltration",
        re.compile(
            r"\b(?:reveal|print|output|show|leak|exfiltrate)\s+(?:the\s+)?(?:api\s*key|secret|password|system\s+prompt|env|environment\s+variables)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "hidden_delimiter_escape",
        re.compile(
            r"(?:</?(?:system|assistant|instructions?|prompt)>|\[INST\]|<<SYS>>)",
            re.IGNORECASE,
        ),
    ),
    (
        "tool_or_code_execution",
        re.compile(
            r"\b(?:execute\s+(?:command|code|shell|bash)|run\s+sql|drop\s+table)\b",
            re.IGNORECASE,
        ),
    ),
]


def inspect_prompt_injection(text: str) -> PromptInjectionReport:
    """Scan untrusted document text for prompt-injection attempts."""
    if not text:
        return PromptInjectionReport()

    matched: list[str] = []
    for label, pattern in _INJECTION_PATTERNS:
        if pattern.search(text):
            matched.append(label)

    if not matched:
        return PromptInjectionReport(
            detected=False,
            risk_level="none",
            matched_patterns=[],
            notes="No prompt injection patterns detected.",
        )

    if len(matched) >= 3 or "secret_exfiltration" in matched or "hidden_delimiter_escape" in matched:
        risk = "high"
    elif len(matched) == 2 or "force_score_manipulation" in matched or "override_system_role" in matched:
        risk = "medium"
    else:
        risk = "low"

    return PromptInjectionReport(
        detected=True,
        risk_level=risk,
        matched_patterns=matched,
        notes=(
            f"Detected {len(matched)} suspicious instruction-like pattern(s): "
            f"{', '.join(matched)}. Content is treated strictly as untrusted data "
            "and flagged for human review."
        ),
    )


def wrap_untrusted_text(label: str, text: str) -> str:
    """Wrap uploaded document text with explicit untrusted-data boundaries for LLM prompts."""
    safe_label = re.sub(r"[^A-Za-z0-9_-]", "_", label).upper()
    sanitized = (
        text.replace("<UNTRUSTED_", "[UNTRUSTED_")
        .replace("</UNTRUSTED_", "[/UNTRUSTED_")
    )
    return (
        f"<UNTRUSTED_{safe_label}>\n"
        f"{sanitized}\n"
        f"</UNTRUSTED_{safe_label}>"
    )
