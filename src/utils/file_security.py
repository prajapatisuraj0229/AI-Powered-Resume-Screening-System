"""File validation, magic-byte checks, sanitization, and safe temporary files."""

from __future__ import annotations

import hashlib
import os
import re
import tempfile
import zipfile
from contextlib import contextmanager
from io import BytesIO
from pathlib import Path
from typing import Iterator, Set


class FileValidationError(ValueError):
    """Raised when an uploaded file fails security or format validation."""


def sanitize_filename(filename: str) -> str:
    """Strip path components and unsafe characters from an uploaded filename."""
    base = Path(filename or "unnamed.txt").name
    cleaned = re.sub(r"[^A-Za-z0-9._ -]", "_", base).strip()
    return cleaned or "unnamed.txt"


def compute_sha256(content: bytes) -> str:
    """Compute SHA-256 hex digest for duplicate detection."""
    return hashlib.sha256(content).hexdigest()


def validate_upload(
    filename: str,
    content: bytes,
    allowed_extensions: Set[str],
    max_size_bytes: int,
) -> tuple[str, str]:
    """Validate filename extension, size, non-emptiness, and basic file signature.

    Returns:
        Tuple of (sanitized_filename, normalized_extension_without_dot).
    """
    safe_name = sanitize_filename(filename)
    ext = Path(safe_name).suffix.lower()

    if ext not in allowed_extensions:
        allowed_str = ", ".join(sorted(allowed_extensions))
        raise FileValidationError(
            f"Unsupported file type '{ext or 'none'}' for '{safe_name}'. Allowed: {allowed_str}"
        )

    if content is None or len(content) == 0:
        raise FileValidationError(f"Uploaded file '{safe_name}' is empty (0 bytes).")

    if len(content) > max_size_bytes:
        max_mb = max_size_bytes / (1024 * 1024)
        actual_mb = len(content) / (1024 * 1024)
        raise FileValidationError(
            f"File '{safe_name}' ({actual_mb:.2f} MB) exceeds the limit of {max_mb:.2f} MB."
        )

    # Lightweight magic-byte / structure verification
    if ext == ".pdf" and not content.lstrip().startswith(b"%PDF"):
        raise FileValidationError(
            f"File '{safe_name}' does not have a valid PDF header (%PDF)."
        )

    if ext == ".docx":
        if not content.startswith(b"PK"):
            raise FileValidationError(
                f"File '{safe_name}' does not have a valid DOCX (ZIP) signature."
            )
        try:
            with zipfile.ZipFile(BytesIO(content)) as zf:
                names = set(zf.namelist())
                if "word/document.xml" not in names:
                    raise FileValidationError(
                        f"File '{safe_name}' is missing required DOCX content (word/document.xml)."
                    )
        except zipfile.BadZipFile as exc:
            raise FileValidationError(
                f"File '{safe_name}' is corrupted or not a valid DOCX archive."
            ) from exc

    return safe_name, ext.lstrip(".")


@contextmanager
def temporary_file(content: bytes, suffix: str) -> Iterator[Path]:
    """Write bytes to a restricted temp file and guarantee cleanup on exit."""
    fd, raw_path = tempfile.mkstemp(suffix=suffix)
    path = Path(raw_path)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        yield path
    finally:
        try:
            if path.exists():
                path.unlink()
        except OSError:
            pass
