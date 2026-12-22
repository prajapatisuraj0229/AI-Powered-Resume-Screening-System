"""Tests for PDF, DOCX, and TXT parsing, validation, and duplicate detection."""

from __future__ import annotations

from io import BytesIO

import pytest

from src.parsers.document_parser import DocumentParseError, parse_resume_bytes, parse_resume_text
from src.utils.file_security import sanitize_filename


def test_sanitize_filename_strips_traversal():
    assert sanitize_filename("../../etc/passwd.txt") == "passwd.txt"
    assert sanitize_filename("bad*name?.pdf") == "bad_name_.pdf"


def test_parse_empty_and_invalid_files():
    with pytest.raises(DocumentParseError):
        parse_resume_bytes("empty.txt", b"")

    with pytest.raises(DocumentParseError):
        parse_resume_bytes("malware.exe", b"MZ\x90\x00")

    with pytest.raises(DocumentParseError):
        parse_resume_bytes("fake.pdf", b"not a real pdf header")

    with pytest.raises(DocumentParseError):
        parse_resume_bytes("fake.docx", b"not a zip archive")

    with pytest.raises(DocumentParseError):
        parse_resume_bytes("tiny.txt", b"hi")


def test_parse_txt_and_duplicate_detection(strong_resume_text: str):
    seen: dict[str, str] = {}
    raw = strong_resume_text.encode("utf-8")
    doc1 = parse_resume_bytes("resume_a.txt", raw, seen_hashes=seen)
    doc2 = parse_resume_bytes("resume_b.txt", raw, seen_hashes=seen)

    assert doc1.is_duplicate is False
    assert doc2.is_duplicate is True
    assert doc2.duplicate_of == doc1.doc_id
    assert "experience" in doc1.sections
    assert "skills" in doc1.sections


def test_parse_size_limit():
    with pytest.raises(DocumentParseError, match="exceeds the limit"):
        parse_resume_bytes("big.txt", b"word " * 100, max_size_bytes=50)


def test_parse_pdf_roundtrip(strong_resume_text: str):
    fitz = pytest.importorskip("fitz")
    pdf = fitz.open()
    page = pdf.new_page()
    page.insert_textbox(fitz.Rect(40, 40, 560, 760), strong_resume_text, fontsize=9)
    pdf_bytes = pdf.tobytes()
    pdf.close()

    parsed = parse_resume_bytes("synthetic.pdf", pdf_bytes)
    assert parsed.file_type == "pdf"
    assert parsed.page_count == 1
    assert "Python" in parsed.cleaned_text
    assert "FastAPI" in parsed.cleaned_text


def test_parse_docx_roundtrip(strong_resume_text: str):
    docx = pytest.importorskip("docx")
    document = docx.Document()
    for line in strong_resume_text.split("\n"):
        if line.strip():
            document.add_paragraph(line.strip())
    buf = BytesIO()
    document.save(buf)

    parsed = parse_resume_bytes("synthetic.docx", buf.getvalue())
    assert parsed.file_type == "docx"
    assert "LangGraph" in parsed.cleaned_text
    assert "PyTorch" in parsed.cleaned_text


def test_parse_resume_text_helper():
    parsed = parse_resume_text("Python developer with FastAPI and SQL experience.", filename="cand")
    assert parsed.filename == "cand.txt"
    assert parsed.word_count >= 5
