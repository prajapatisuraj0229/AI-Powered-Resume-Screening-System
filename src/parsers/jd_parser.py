"""Job description parser supporting TXT, PDF, DOCX, and pasted text."""

from __future__ import annotations

from typing import Optional

from src.parsers.document_parser import DocumentParseError, parse_resume_bytes
from src.preprocessing.text_cleaner import clean_text


def parse_jd_text(text: str) -> str:
    """Validate and clean pasted job description text."""
    cleaned = clean_text(text or "")
    if not cleaned or len(cleaned.split()) < 3:
        raise DocumentParseError("Job description text is empty or too short to analyze.")
    return cleaned


def parse_jd_bytes(filename: str, content: bytes, max_size_bytes: Optional[int] = None) -> str:
    """Validate and extract text from an uploaded job description file."""
    doc = parse_resume_bytes(filename, content, max_size_bytes=max_size_bytes)
    return doc.cleaned_text
