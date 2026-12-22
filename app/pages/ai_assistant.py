"""Page 7: Session-Isolated FAISS RAG Resume Assistant."""

from __future__ import annotations

import streamlit as st

from src.rag.assistant import get_rag_assistant


def render() -> None:
    st.header("AI Resume Assistant (Session-Isolated RAG)")
    st.write(
        "Ask questions grounded strictly in the uploaded resume content stored in **your isolated session index**. "
        "Works locally with FAISS + Sentence Transformers (or TF-IDF fallback) without external API keys."
    )

    profiles = st.session_state["resume_profiles"]
    if not profiles:
        st.warning("Please upload or load at least one resume on **Resume Upload** first.")
        return

    sid = st.session_state["session_id"]
    assistant = get_rag_assistant()

    # Ensure docs are indexed for current session
    indexed = set(assistant.list_session_docs(sid))
    for doc_id, parsed in st.session_state["parsed_docs"].items():
        if doc_id not in indexed:
            assistant.index_document(sid, parsed)

    doc_options = {p.filename: doc_id for doc_id, p in profiles.items()}
    selected_name = st.selectbox("Target Resume", list(doc_options.keys()))
    selected_id = doc_options[selected_name]

    st.markdown("**Quick Example Questions**")
    examples = [
        "Which technical skills match this job description?",
        "What evidence supports the candidate's Python experience?",
        "Which required qualifications are not mentioned?",
        "What improvements could make this resume more relevant?",
    ]
    ex_cols = st.columns(2)
    chosen_example = ""
    for idx, ex in enumerate(examples):
        if ex_cols[idx % 2].button(ex, key=f"ex_q_{idx}", use_container_width=True):
            chosen_example = ex

    question = st.text_input(
        "Ask a question about this resume",
        value=chosen_example,
        placeholder="e.g. What evidence supports FastAPI or RAG experience?",
    )

    if st.button("Ask Assistant", type="primary") or chosen_example:
        query = (chosen_example or question).strip()
        if not query:
            st.warning("Please enter a question.")
        else:
            with st.spinner("Retrieving evidence chunks..."):
                rag_res = assistant.answer_question(
                    session_id=sid,
                    doc_id=selected_id,
                    question=query,
                    job_description_text=st.session_state.get("jd_text") or None,
                    top_k=4,
                )
            st.session_state["rag_history"].insert(0, rag_res)

    for item in st.session_state["rag_history"][:6]:
        with st.container(border=True):
            st.markdown(f"**Q:** {item.question}")
            st.markdown(item.answer)
            st.caption(
                f"Source: `{item.answer_source}` | Missing info flag: `{item.missing_information_detected}`"
            )
            if item.citations:
                with st.expander("View Retrieved Resume Section Citations"):
                    for c in item.citations:
                        st.markdown(f"- **[{c.section}]** (score `{c.score:.2f}`): {c.text}")
