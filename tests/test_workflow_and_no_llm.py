"""Tests for LangGraph 8-node workflow and zero-LLM-credential operation."""

from __future__ import annotations

from src.agents.llm_provider import generate_optional_llm_text, is_llm_available
from src.agents.workflow import run_screening_workflow


def test_zero_llm_credentials_default(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "none")
    monkeypatch.setenv("LLM_API_KEY", "")
    monkeypatch.setenv("ALLOW_EXTERNAL_LLM_TRANSMISSION", "false")
    from src.config import get_settings

    get_settings.cache_clear()
    try:
        assert is_llm_available() is False
        assert generate_optional_llm_text("sys", "usr") is None
    finally:
        get_settings.cache_clear()


def test_external_llm_blocked_without_explicit_consent(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "openai_compatible")
    monkeypatch.setenv("LLM_API_KEY", "sk-test-not-real")
    monkeypatch.setenv("ALLOW_EXTERNAL_LLM_TRANSMISSION", "false")
    from src.config import get_settings

    get_settings.cache_clear()
    try:
        assert is_llm_available() is False
        assert generate_optional_llm_text("sys", "usr") is None
    finally:
        get_settings.cache_clear()


def test_langgraph_workflow_runs_without_llm(sample_jd_text: str, strong_resume_text: str, fast_embedder):
    wf = run_screening_workflow(
        job_description_text=sample_jd_text,
        resume_text=strong_resume_text,
        resume_filename="strong.txt",
        embedder=fast_embedder,
    )
    assert wf.workflow_trace == [
        "document_ingestion",
        "text_extraction",
        "skill_extraction",
        "job_requirement_extraction",
        "semantic_matching",
        "evidence_retrieval",
        "explanation_generation",
        "human_review",
    ]
    assert wf.llm_used is False
    assert wf.match_result.human_review_required is True
    assert "Human review required" in wf.human_review_summary
