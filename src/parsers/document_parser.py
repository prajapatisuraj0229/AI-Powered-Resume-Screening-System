"""Hardened resume parser supporting PDF (PyMuPDF), DOCX (python-docx), and TXT."""

from __future__ import annotations

import uuid
from io import BytesIO
from pathlib import Path
from typing import Dict, Optional, Set

from src.config import get_settings
from src.preprocessing.pii_redactor import redact_pii
from src.preprocessing.sanitizer import inspect_prompt_injection
from src.preprocessing.text_cleaner import clean_text, extract_sections
from src.schemas.models import ParsedDocument
from src.utils.file_security import (
    FileValidationError,
    compute_sha256,
    sanitize_filename,
    temporary_file,
    validate_upload,
)
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


class DocumentParseError(ValueError):
    """Raised when a document cannot be reliably extracted into text."""


def _extract_pdf_text(content: bytes, filename: str) -> tuple[str, int]:
    """Extract text from PDF bytes using PyMuPDF."""
    try:
        import pymupdf
    except ImportError as exc:
        raise DocumentParseError(
            "PyMuPDF (pymupdf) is not installed. Cannot parse PDF files."
        ) from exc

    try:
        with temporary_file(content, suffix=".pdf") as tmp_path:
            doc = pymupdf.open(str(tmp_path))
            try:
                if doc.is_encrypted:
                    raise DocumentParseError(
                        f"PDF '{filename}' is password-protected and cannot be parsed."
                    )
                page_count = len(doc)
                if page_count == 0:
                    raise DocumentParseError(f"PDF '{filename}' contains 0 pages.")
                pages = [page.get_text("text") for page in doc]
            finally:
                doc.close()
    except DocumentParseError:
        raise
    except Exception as exc:
        raise DocumentParseError(
            f"Failed to parse PDF '{filename}': unreadable or corrupted document."
        ) from exc

    return "\n\n".join(pages), page_count


def _extract_docx_text(content: bytes, filename: str) -> tuple[str, int]:
    """Extract paragraph and table text from DOCX bytes using python-docx."""
    try:
        from docx import Document
    except ImportError as exc:
        raise DocumentParseError(
            "python-docx is not installed. Cannot parse DOCX files."
        ) from exc

    try:
        doc = Document(BytesIO(content))
        parts: list[str] = []
        for para in doc.paragraphs:
            if para.text and para.text.strip():
                parts.append(para.text.strip())
        for table in doc.tables:
            for row in table.rows:
                row_text = " | ".join(
                    cell.text.strip() for cell in row.cells if cell.text and cell.text.strip()
                )
                if row_text:
                    parts.append(row_text)
    except Exception as exc:
        raise DocumentParseError(
            f"Failed to parse DOCX '{filename}': unreadable or corrupted document."
        ) from exc

    return "\n".join(parts), 1


def _extract_txt_text(content: bytes, filename: str) -> tuple[str, int]:
    """Decode plain text bytes with UTF-8/latin-1 fallback."""
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text = content.decode("latin-1")
            except Exception as exc:
                raise DocumentParseError(
                    f"Failed to decode text file '{filename}'."
                ) from exc
    return text, 1


def _build_parsed_document(
    safe_name: str,
    file_type: str,
    file_size_bytes: int,
    sha256: str,
    raw_text: str,
    page_count: int,
    seen_hashes: Optional[Dict[str, str]] = None,
) -> ParsedDocument:
    cleaned = clean_text(raw_text)
    if not cleaned or len(cleaned.split()) < 3:
        raise DocumentParseError(
            f"Document '{safe_name}' appears empty or contains no readable text "
            "(if it is a scanned image PDF, OCR is required)."
        )

    redacted, _ = redact_pii(cleaned)
    sections = extract_sections(redacted)
    injection_report = inspect_prompt_injection(cleaned)

    doc_id = f"doc_{uuid.uuid4().hex[:12]}"
    is_duplicate = False
    duplicate_of = None
    if seen_hashes is not None:
        if sha256 in seen_hashes:
            is_duplicate = True
            duplicate_of = seen_hashes[sha256]
        else:
            seen_hashes[sha256] = doc_id

    # Privacy-safe log: metadata only, never raw resume content
    logger.info(
        "Parsed document id=%s type=%s size=%d words=%d pages=%d duplicate=%s injection_risk=%s",
        doc_id,
        file_type,
        file_size_bytes,
        len(cleaned.split()),
        page_count,
        is_duplicate,
        injection_report.risk_level,
    )

    return ParsedDocument(
        doc_id=doc_id,
        filename=safe_name,
        file_type=file_type,  # type: ignore[arg-type]
        file_size_bytes=file_size_bytes,
        sha256=sha256,
        page_count=page_count,
        raw_text=raw_text,
        cleaned_text=cleaned,
        redacted_text=redacted,
        word_count=len(cleaned.split()),
        is_duplicate=is_duplicate,
        duplicate_of=duplicate_of,
        sections=sections,
        injection_report=injection_report,
    )


def parse_resume_bytes(
    filename: str,
    content: bytes,
    allowed_extensions: Optional[Set[str]] = None,
    max_size_bytes: Optional[int] = None,
    seen_hashes: Optional[Dict[str, str]] = None,
) -> ParsedDocument:
    """Validate and parse uploaded resume bytes into a structured ParsedDocument."""
    settings = get_settings()
    allowed = allowed_extensions or settings.allowed_extensions_set
    max_bytes = max_size_bytes or settings.max_upload_size_bytes

    try:
        safe_name, file_type = validate_upload(filename, content, allowed, max_bytes)
    except FileValidationError as exc:
        raise DocumentParseError(str(exc)) from exc

    sha256 = compute_sha256(content)

    if file_type == "pdf":
        raw_text, page_count = _extract_pdf_text(content, safe_name)
    elif file_type == "docx":
        raw_text, page_count = _extract_docx_text(content, safe_name)
    elif file_type == "txt":
        raw_text, page_count = _extract_txt_text(content, safe_name)
    else:
        raise DocumentParseError(f"Unsupported file type: {file_type}")

    return _build_parsed_document(
        safe_name=safe_name,
        file_type=file_type,
        file_size_bytes=len(content),
        sha256=sha256,
        raw_text=raw_text,
        page_count=page_count,
        seen_hashes=seen_hashes,
    )


def parse_resume_file(
    file_path: Path | str,
    seen_hashes: Optional[Dict[str, str]] = None,
) -> ParsedDocument:
    """Parse a resume directly from a local file path."""
    path = Path(file_path)
    if not path.exists() or not path.is_file():
        raise DocumentParseError(f"File not found: '{path.name}'.")
    content = path.read_bytes()
    return parse_resume_bytes(path.name, content, seen_hashes=seen_hashes)


def parse_resume_text(
    text: str,
    filename: str = "resume.txt",
    seen_hashes: Optional[Dict[str, str]] = None,
) -> ParsedDocument:
    """Parse pasted plain text resume content."""
    safe_name = sanitize_filename(filename)
    if not safe_name.lower().endswith(".txt"):
        safe_name = f"{safe_name}.txt"
    content = (text or "").encode("utf-8")
    return parse_resume_bytes(safe_name, content, seen_hashes=seen_hashes)
