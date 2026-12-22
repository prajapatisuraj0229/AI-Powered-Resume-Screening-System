"""Streamlit session state management with strict per-session candidate isolation."""

from __future__ import annotations

import uuid
from typing import Dict

import streamlit as st

from src.config import get_settings
from src.schemas.models import JobDescriptionProfile, ParsedDocument, ResumeProfile


def init_session_state() -> None:
    """Initialize isolated session state keys once per browser session."""
    settings = get_settings()
    if "session_id" not in st.session_state:
        st.session_state["session_id"] = f"sess_{uuid.uuid4().hex[:12]}"
    if "parsed_docs" not in st.session_state:
        st.session_state["parsed_docs"] = {}  # type: Dict[str, ParsedDocument]
    if "resume_profiles" not in st.session_state:
        st.session_state["resume_profiles"] = {}  # type: Dict[str, ResumeProfile]
    if "seen_hashes" not in st.session_state:
        st.session_state["seen_hashes"] = {}  # type: Dict[str, str]
    if "jd_text" not in st.session_state:
        st.session_state["jd_text"] = ""
    if "jd_title" not in st.session_state:
        st.session_state["jd_title"] = ""
    if "jd_profile" not in st.session_state:
        st.session_state["jd_profile"] = None  # type: JobDescriptionProfile | None
    if "match_results" not in st.session_state:
        st.session_state["match_results"] = {}
    if "rag_history" not in st.session_state:
        st.session_state["rag_history"] = []
    if "weights" not in st.session_state:
        st.session_state["weights"] = settings.normalized_weights.copy()


def clear_session_data() -> None:
    """Clear all uploaded candidate documents and isolated RAG index for this session."""
    from src.rag.assistant import get_rag_assistant

    sid = st.session_state.get("session_id")
    if sid:
        get_rag_assistant().clear_session(sid)
    st.session_state["parsed_docs"] = {}
    st.session_state["resume_profiles"] = {}
    st.session_state["seen_hashes"] = {}
    st.session_state["match_results"] = {}
    st.session_state["rag_history"] = []
