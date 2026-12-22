"""Page 3: Job Description Analyzer."""

from __future__ import annotations

import streamlit as st

from app.components import render_skill_chips
from src.config import get_settings
from src.nlp.jd_analyzer import analyze_job_description
from src.parsers.document_parser import DocumentParseError
from src.parsers.jd_parser import parse_jd_bytes, parse_jd_text


def render() -> None:
    settings = get_settings()
    st.header("Job Description Analyzer")
    st.write("Paste a job description, upload a PDF/DOCX/TXT file, or pick a synthetic sample JD.")

    # Quick synthetic JD loader
    jds_dir = settings.synthetic_jds_dir
    if jds_dir.exists():
        sample_files = sorted(jds_dir.glob("*.txt"))
        if sample_files:
            cols = st.columns([3, 1])
            choice = cols[0].selectbox(
                "Load a synthetic sample job description",
                options=["-- Select sample --"] + [p.name for p in sample_files],
            )
            if cols[1].button("Load Sample") and choice != "-- Select sample --":
                raw = (jds_dir / choice).read_text(encoding="utf-8")
                st.session_state["jd_text"] = raw
                st.session_state["jd_title"] = ""
                st.session_state["jd_profile"] = analyze_job_description(raw)
                st.success(f"Loaded `{choice}`.")

    uploaded_jd = st.file_uploader("Or upload a JD file (PDF, DOCX, TXT)", type=["pdf", "docx", "txt"])
    if uploaded_jd and st.button("Extract Text from JD File"):
        try:
            text = parse_jd_bytes(uploaded_jd.name, uploaded_jd.getvalue())
            st.session_state["jd_text"] = text
            st.session_state["jd_profile"] = analyze_job_description(text)
            st.success(f"Extracted JD from `{uploaded_jd.name}`.")
        except DocumentParseError as exc:
            st.error(str(exc))

    title_input = st.text_input("Job Title (optional)", value=st.session_state.get("jd_title", ""))
    jd_input = st.text_area(
        "Job Description Text",
        value=st.session_state.get("jd_text", ""),
        height=260,
        placeholder="Paste job title, summary, required skills, preferred skills, and responsibilities...",
    )

    if st.button("Analyze Job Description", type="primary"):
        try:
            cleaned = parse_jd_text(jd_input)
            profile = analyze_job_description(cleaned, title=title_input or None)
            st.session_state["jd_text"] = cleaned
            st.session_state["jd_title"] = profile.title
            st.session_state["jd_profile"] = profile
            st.session_state["match_results"] = {}  # reset stale scores
            st.success(f"Analyzed JD: **{profile.title}**")
        except DocumentParseError as exc:
            st.error(str(exc))

    jd = st.session_state.get("jd_profile")
    if jd:
        st.divider()
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Role", jd.title[:28])
        c2.metric("Required Skills", len(jd.required_skills))
        c3.metric("Preferred Skills", len(jd.preferred_skills))
        c4.metric("Min Years", f"{jd.min_years_experience:g}+" if jd.min_years_experience is not None else "Not stated")

        if jd.injection_report.detected:
            st.warning(jd.injection_report.notes)

        col_l, col_r = st.columns(2)
        with col_l:
            st.markdown("**Required Skills**")
            render_skill_chips(jd.required_skills, variant="matched")
        with col_r:
            st.markdown("**Preferred Skills**")
            render_skill_chips(jd.preferred_skills, variant="neutral")

        st.markdown("**Top Domain Keywords**")
        render_skill_chips(jd.keywords[:18], variant="warn")

        if jd.qualifications:
            with st.expander("Extracted Qualifications"):
                for q in jd.qualifications:
                    st.write(f"- {q}")
        if jd.responsibilities:
            with st.expander("Extracted Responsibilities"):
                for r in jd.responsibilities:
                    st.write(f"- {r}")
