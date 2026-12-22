"""Page 1: Overview dashboard."""

from __future__ import annotations

import streamlit as st

from app.components import render_disclaimer
from src.config import get_settings


def render() -> None:
    settings = get_settings()
    st.markdown(
        """
        <div class="hero-card">
          <h1>AI Resume Screening System</h1>
          <p>Semantic resume &amp; job description matching platform with PII-redacted NLP extraction,
          configurable hybrid scoring, LangGraph workflow orchestration, and session-isolated FAISS RAG.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    render_disclaimer()

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Resumes in Session", len(st.session_state["resume_profiles"]))
    c2.metric("JD Loaded", "Yes" if st.session_state["jd_profile"] else "No")
    c3.metric("Matches Computed", len(st.session_state["match_results"]))
    c4.metric(
        "Optional LLM",
        settings.llm_provider if (settings.external_llm_ready or settings.local_llm_ready) else "Off (Local NLP)",
    )

    st.subheader("Platform Workflow")
    st.markdown(
        """
        1. **Resume Upload** — Upload PDF, DOCX, or TXT resumes (or load labeled synthetic demos) with validation, duplicate detection, and PII redaction.
        2. **Job Description Analyzer** — Paste or upload a job description to extract required skills, preferred skills, qualifications, and keywords.
        3. **Resume Match Analysis** — Run the 8-node LangGraph workflow combining TF-IDF, Sentence Transformer embeddings, required skill coverage, and evidence excerpts.
        4. **Candidate Comparison** — Compare multiple resumes side by side for human-in-the-loop review with transparent scores and review flags.
        5. **Skill Gap Analysis** — Inspect matched/missing skills by category and grounded, non-fabricating resume improvement suggestions.
        6. **AI Resume Assistant** — Ask evidence-grounded questions against a session-isolated FAISS vector index.
        7. **Report Export** — Download structured reports in JSON, CSV, Markdown, or PDF.
        """
    )

    col_a, col_b = st.columns(2)
    with col_a:
        st.info(
            "**Privacy & Fairness by Design**\n\n"
            "- Personal identifiers (email, phone, profile links, demographics, header names) are redacted before scoring.\n"
            "- Uploaded files are validated and parsed safely; raw resume text is never logged.\n"
            "- Each browser session is strictly isolated via a unique `session_id`."
        )
    with col_b:
        st.success(
            "**Zero-API-Key Core Operation**\n\n"
            "- Parsing, NLP skill extraction, TF-IDF + `all-MiniLM-L6-v2` semantic matching, "
            "evidence retrieval, LangGraph workflow, and FAISS RAG all run locally.\n"
            "- Optional external LLM calls require explicit opt-in via `ALLOW_EXTERNAL_LLM_TRANSMISSION=true`."
        )

    st.caption(
        "Developer & Contributor: **Suraj Prajapati** | Upstream MIT Copyright © 2018 CodeByte (see `ATTRIBUTION.md`)."
    )
