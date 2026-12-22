"""Optional environment-configured LLM provider (OpenAI-compatible or local Ollama).

Core application works completely without any LLM API credentials.
External API transmission is BLOCKED unless ALLOW_EXTERNAL_LLM_TRANSMISSION=true.
"""

from __future__ import annotations

from typing import Optional

import httpx

from src.config import get_settings
from src.utils.logging_config import get_logger

logger = get_logger(__name__)


def is_llm_available() -> bool:
    """Return True if an LLM provider is safely configured and consented."""
    settings = get_settings()
    return settings.external_llm_ready or settings.local_llm_ready


def generate_optional_llm_text(
    system_prompt: str,
    user_prompt: str,
    timeout_seconds: float = 25.0,
) -> Optional[str]:
    """Call configured LLM provider if enabled and consented; otherwise return None."""
    settings = get_settings()

    if settings.llm_provider == "none":
        return None

    if settings.llm_provider == "openai_compatible":
        if not settings.allow_external_llm_transmission:
            logger.info(
                "External LLM call skipped: ALLOW_EXTERNAL_LLM_TRANSMISSION is false."
            )
            return None
        if not settings.llm_api_key.strip():
            logger.info("External LLM call skipped: LLM_API_KEY is empty.")
            return None
        url = settings.llm_base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {settings.llm_api_key.strip()}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": settings.llm_model,
            "temperature": 0.1,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
                response.raise_for_status()
                data = response.json()
                return str(data["choices"][0]["message"]["content"]).strip()
        except Exception as exc:
            logger.warning("Optional external LLM call failed (%s); using deterministic fallback.", type(exc).__name__)
            return None

    if settings.llm_provider == "ollama":
        url = settings.ollama_base_url.rstrip("/") + "/api/chat"
        payload = {
            "model": settings.ollama_model,
            "stream": False,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        try:
            with httpx.Client(timeout=timeout_seconds) as client:
                response = client.post(url, json=payload)
                response.raise_for_status()
                data = response.json()
                return str(data.get("message", {}).get("content", "")).strip() or None
        except Exception as exc:
            logger.warning("Optional Ollama call failed (%s); using deterministic fallback.", type(exc).__name__)
            return None

    return None
