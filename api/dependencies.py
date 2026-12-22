"""FastAPI dependencies including optional environment-based API key auth."""

from __future__ import annotations

import secrets
from typing import Optional

from fastapi import Header, HTTPException, status

from src.config import get_settings


def verify_api_key(x_api_key: Optional[str] = Header(default=None)) -> None:
    """Enforce constant-time API key validation only when API_AUTH_ENABLED=true."""
    settings = get_settings()
    if not settings.api_auth_enabled:
        return
    expected = settings.api_auth_key.strip()
    if not expected:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="API authentication is enabled but API_AUTH_KEY is not configured.",
        )
    if not x_api_key or not secrets.compare_digest(x_api_key, expected):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing X-API-Key header.",
        )
