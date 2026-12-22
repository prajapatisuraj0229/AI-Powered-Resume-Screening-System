"""Page 8: Report Export (JSON, CSV, Markdown, PDF)."""

from __future__ import annotations

import streamlit as st

from src.utils.report_generator import export_batch_csv, export_json, export_markdown, export_pdf


def render() -> None:
    st.header("Report Export")
    st.write("Download structured screening and skill-gap reports with disclaimers and evidence citations.")

    results = st.session_state["match_results"]
    if not results:
        st.warning("No match results yet. Run **Resume Match Analysis** or **Candidate Comparison** first.")
        return

    all_list = sorted(results.values(), key=lambda r: r.scores.hybrid_relevance_score, reverse=True)
    st.subheader("Batch Export (All Compared Resumes)")
    st.download_button(
        label="Download Comparison CSV",
        data=export_batch_csv(all_list),
        file_name="resume_comparison_report.csv",
        mime="text/csv",
    )

    st.divider()
    st.subheader("Individual Candidate Report")
    options = {f"{r.filename} ({r.scores.hybrid_relevance_percent:.1f}%)": r.doc_id for r in all_list}
    label = st.selectbox("Select Result to Export", list(options.keys()))
    selected = results[options[label]]
    stem = selected.filename.rsplit(".", 1)[0]

    c1, c2, c3, c4 = st.columns(4)
    c1.download_button(
        "JSON",
        data=export_json(selected),
        file_name=f"{stem}_report.json",
        mime="application/json",
        use_container_width=True,
    )
    c2.download_button(
        "CSV",
        data=export_batch_csv([selected]),
        file_name=f"{stem}_report.csv",
        mime="text/csv",
        use_container_width=True,
    )
    c3.download_button(
        "Markdown",
        data=export_markdown(selected),
        file_name=f"{stem}_report.md",
        mime="text/markdown",
        use_container_width=True,
    )
    try:
        pdf_bytes = export_pdf(selected)
        c4.download_button(
            "PDF",
            data=pdf_bytes,
            file_name=f"{stem}_report.pdf",
            mime="application/pdf",
            use_container_width=True,
        )
    except Exception as exc:
        c4.caption(f"PDF unavailable: {exc}")

    with st.expander("Preview Markdown Report"):
        st.markdown(export_markdown(selected).decode("utf-8"))
