"""Page 5: Batch Candidate Comparison for Human Review."""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from app.components import render_disclaimer
from src.matching.hybrid_matcher import match_batch
from src.schemas.models import HybridWeights


def render() -> None:
    st.header("Candidate Comparison for Human Review")
    render_disclaimer()

    profiles = list(st.session_state["resume_profiles"].values())
    jd = st.session_state["jd_profile"]
    if not profiles:
        st.warning("Upload or load resumes on **Resume Upload** first.")
        return
    if not jd:
        st.warning("Analyze a job description on **Job Description Analyzer** first.")
        return

    if st.button("Compare All Resumes Against JD", type="primary"):
        weights = HybridWeights(
            semantic=st.session_state["weights"]["semantic"],
            required_skills=st.session_state["weights"]["required_skills"],
            evidence=st.session_state["weights"]["evidence"],
        )
        with st.spinner(f"Scoring {len(profiles)} resume(s) against '{jd.title}'..."):
            batch = match_batch(profiles, jd, weights=weights)
            for item in batch.results:
                st.session_state["match_results"][item.doc_id] = item
        st.success(f"Compared {len(batch.results)} resume(s). Results are sorted by relevance estimate for human review.")

    results = list(st.session_state["match_results"].values())
    if not results:
        st.info("Click **Compare All Resumes Against JD** to populate the comparison table.")
        return

    results.sort(key=lambda r: r.scores.hybrid_relevance_score, reverse=True)
    rows = [
        {
            "Resume": r.filename,
            "Hybrid Relevance %": r.scores.hybrid_relevance_percent,
            "Semantic Cosine": r.scores.semantic_cosine,
            "TF-IDF Cosine": r.scores.tfidf_cosine,
            "Req Skills %": round(r.scores.required_skill_coverage * 100, 1),
            "Evidence %": round(r.scores.evidence_score * 100, 1),
            "Matched Skills": len(r.skill_gap.matched_required_skills),
            "Missing Skills": len(r.skill_gap.missing_required_skills),
            "Flags": "; ".join(r.review_flags) if r.review_flags else "None",
        }
        for r in results
    ]
    df = pd.DataFrame(rows)
    st.dataframe(df, use_container_width=True, hide_index=True)

    fig = px.bar(
        df,
        x="Resume",
        y="Hybrid Relevance %",
        color="Req Skills %",
        title=f"Relevance Estimates vs '{jd.title}' (For Human Review Only)",
        text="Hybrid Relevance %",
        color_continuous_scale="Blues",
    )
    fig.update_layout(yaxis_range=[0, 110], height=360)
    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "No candidate is automatically rejected or selected. Review flags, evidence excerpts, "
        "and full resumes directly before making any human decision."
    )
