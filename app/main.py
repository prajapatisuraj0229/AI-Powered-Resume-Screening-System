"""Streamlit application entrypoint for AI Resume Screening System."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import streamlit as st

from app.components import inject_custom_css
from app.pages import (
    ai_assistant,
    candidate_comparison,
    jd_analyzer,
    match_analysis,
    overview,
    report_export,
    resume_upload,
    skill_gap,
)
from app.state import clear_session_data, init_session_state

PAGES = {
    "Overview": overview.render,
    "Resume Upload": resume_upload.render,
    "Job Description Analyzer": jd_analyzer.render,
    "Resume Match Analysis": match_analysis.render,
    "Candidate Comparison": candidate_comparison.render,
    "Skill Gap Analysis": skill_gap.render,
    "AI Resume Assistant": ai_assistant.render,
    "Report Export": report_export.render,
}


def main() -> None:
    st.set_page_config(
        page_title="AI Resume Screening System",
        page_icon="📄",
        layout="wide",
        initial_sidebar_state="expanded",
    )
    inject_custom_css()
    init_session_state()

    with st.sidebar:
        st.title("AI Resume Screening")
        st.caption("Human-in-the-loop semantic matching")
        selection = st.radio("Navigation", list(PAGES.keys()), label_visibility="collapsed")
        st.divider()
        st.caption(f"Session ID: `{st.session_state['session_id']}`")
        st.caption(f"Resumes loaded: **{len(st.session_state['resume_profiles'])}**")
        if st.button("Clear Session Data", use_container_width=True):
            clear_session_data()
            st.rerun()

    PAGES[selection]()


if __name__ == "__main__":
    main()
