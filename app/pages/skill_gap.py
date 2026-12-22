"""Page 6: Skill Gap Analysis & Grounded Resume Improvement Assistant."""

from __future__ import annotations

import streamlit as st

from app.components import render_skill_chips
from src.matching.improvement_advisor import build_skill_gap_analysis


def render() -> None:
    st.header("Skill Gap Analysis & Resume Improvement Assistant")
    st.write(
        "Identifies missing requirements and generates **strictly grounded** improvement suggestions. "
        "This tool never recommends adding skills, certifications, or experience you do not possess."
    )

    profiles = st.session_state["resume_profiles"]
    jd = st.session_state["jd_profile"]
    if not profiles or not jd:
        st.warning("Please load at least one resume and analyze a job description first.")
        return

    doc_options = {p.filename: doc_id for doc_id, p in profiles.items()}
    selected_name = st.selectbox("Select Resume", list(doc_options.keys()))
    selected_id = doc_options[selected_name]
    profile = profiles[selected_id]

    gap = build_skill_gap_analysis(profile, jd)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Matched Required", len(gap.matched_required_skills))
    c2.metric("Missing Required", len(gap.missing_required_skills))
    c3.metric("Matched Preferred", len(gap.matched_preferred_skills))
    c4.metric("Extra Skills", len(gap.additional_candidate_skills))

    st.info(gap.experience_alignment_note)

    col_l, col_r = st.columns(2)
    with col_l:
        st.subheader("Matched Required Skills")
        render_skill_chips(gap.matched_required_skills, variant="matched")
        st.subheader("Matched Preferred Skills")
        render_skill_chips(gap.matched_preferred_skills, variant="neutral")
    with col_r:
        st.subheader("Missing Required Skills")
        render_skill_chips(gap.missing_required_skills, variant="missing")
        st.subheader("Missing Preferred Skills")
        render_skill_chips(gap.missing_preferred_skills, variant="warn")

    st.subheader("Keyword Suggestions (Use Only Where Accurate)")
    render_skill_chips(gap.keyword_suggestions, variant="neutral")

    st.subheader("Evidence-Based Resume Improvement Suggestions")
    for sug in gap.improvement_suggestions:
        badge = "🔴" if sug.priority == "high" else "🟡" if sug.priority == "medium" else "🟢"
        with st.expander(f"{badge} [{sug.priority.upper()}] {sug.title} ({sug.category})", expanded=(sug.priority == "high")):
            st.write(sug.suggestion)
            st.caption(f"Grounding note: {sug.grounding_note}")
