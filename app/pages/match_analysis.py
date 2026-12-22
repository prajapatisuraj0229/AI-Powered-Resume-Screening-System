"""Page 4: Single Resume Match Analysis via LangGraph workflow."""

from __future__ import annotations

import streamlit as st

from app.components import render_disclaimer, render_score_chart, render_skill_chips
from src.agents.workflow import run_screening_workflow
from src.schemas.models import HybridWeights


def render() -> None:
    st.header("Resume Match Analysis")
    render_disclaimer()

    profiles = st.session_state["resume_profiles"]
    jd = st.session_state["jd_profile"]
    if not profiles:
        st.warning("Please upload or load at least one resume on the **Resume Upload** page.")
        return
    if not jd:
        st.warning("Please analyze a job description on the **Job Description Analyzer** page.")
        return

    with st.expander("Configure Hybrid Scoring Weights", expanded=False):
        c1, c2, c3 = st.columns(3)
        w_sem = c1.slider("Semantic Relevance Weight", 0.0, 1.0, float(st.session_state["weights"]["semantic"]), 0.05)
        w_req = c2.slider("Required Skills Weight", 0.0, 1.0, float(st.session_state["weights"]["required_skills"]), 0.05)
        w_evi = c3.slider("Evidence Weight", 0.0, 1.0, float(st.session_state["weights"]["evidence"]), 0.05)
        st.session_state["weights"] = {"semantic": w_sem, "required_skills": w_req, "evidence": w_evi}

    doc_options = {p.filename: doc_id for doc_id, p in profiles.items()}
    selected_name = st.selectbox("Select Resume", list(doc_options.keys()))
    selected_id = doc_options[selected_name]

    if st.button("Run LangGraph Screening Workflow", type="primary"):
        parsed = st.session_state["parsed_docs"][selected_id]
        weights = HybridWeights(
            semantic=st.session_state["weights"]["semantic"],
            required_skills=st.session_state["weights"]["required_skills"],
            evidence=st.session_state["weights"]["evidence"],
        )
        with st.spinner("Running 8-node LangGraph workflow..."):
            wf = run_screening_workflow(
                job_description_text=st.session_state["jd_text"],
                resume_text=parsed.cleaned_text,
                resume_filename=parsed.filename,
                job_title=jd.title,
                weights=weights,
            )
            st.session_state["match_results"][selected_id] = wf.match_result
            st.session_state["last_workflow_trace"] = wf.workflow_trace
            st.session_state["last_human_review_summary"] = wf.human_review_summary

    result = st.session_state["match_results"].get(selected_id)
    if not result:
        st.info("Click **Run LangGraph Screening Workflow** to evaluate the selected resume.")
        return

    s = result.scores
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Hybrid Relevance Estimate", f"{s.hybrid_relevance_percent:.1f}%")
    m2.metric("Semantic Cosine", f"{s.semantic_cosine:.3f}")
    m3.metric("Required Skill Coverage", f"{s.required_skill_coverage * 100:.0f}%")
    m4.metric("Evidence Score", f"{s.evidence_score * 100:.0f}%")

    if result.review_flags:
        st.warning("Review flags: " + " | ".join(result.review_flags))

    render_score_chart(s)

    st.subheader("Explanation")
    st.write(result.explanation)
    st.caption(f"Explanation source: `{result.explanation_source}` | Embedding backend: `{s.embedding_backend}`")

    if st.session_state.get("last_workflow_trace"):
        with st.expander("LangGraph Workflow Trace"):
            st.code(" → ".join(st.session_state["last_workflow_trace"]), language="text")

    col_l, col_r = st.columns(2)
    with col_l:
        st.markdown("**Matched Required Skills**")
        render_skill_chips(result.skill_gap.matched_required_skills, variant="matched")
    with col_r:
        st.markdown("**Missing Required Skills**")
        render_skill_chips(result.skill_gap.missing_required_skills, variant="missing")

    st.subheader("Supporting Evidence Excerpts")
    if result.evidence:
        for ev in result.evidence:
            st.markdown(
                f"- **[{ev.section}] `{ev.requirement}`** *(relevance {ev.relevance_score:.2f}, {ev.match_type})*: {ev.excerpt}"
            )
    else:
        st.caption("No supporting excerpts retrieved.")
