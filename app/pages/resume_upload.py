"""Page 2: Resume Upload with multi-file validation, synthetic demo loader, and PII redaction preview."""

from __future__ import annotations

import streamlit as st

from app.components import render_skill_chips
from src.config import get_settings
from src.nlp.info_extractor import build_resume_profile
from src.parsers.document_parser import DocumentParseError, parse_resume_bytes, parse_resume_file
from src.rag.assistant import get_rag_assistant


def render() -> None:
    settings = get_settings()
    st.header("Resume Upload & Parsing")
    st.write(
        f"Supported formats: **PDF, DOCX, TXT** (max {settings.max_upload_size_mb:.0f} MB per file). "
        "Files are validated by extension, size, and signature, deduplicated via SHA-256, and PII-redacted before scoring."
    )

    uploaded = st.file_uploader(
        "Upload one or more resumes",
        type=["pdf", "docx", "txt"],
        accept_multiple_files=True,
    )

    assistant = get_rag_assistant()
    sid = st.session_state["session_id"]

    if uploaded:
        if st.button("Process Uploaded Resumes", type="primary"):
            ok_count = 0
            for file_obj in uploaded:
                content = file_obj.getvalue()
                try:
                    parsed = parse_resume_bytes(
                        file_obj.name,
                        content,
                        seen_hashes=st.session_state["seen_hashes"],
                    )
                    if parsed.is_duplicate:
                        st.warning(f"Skipped duplicate file: `{parsed.filename}` (matches `{parsed.duplicate_of}`).")
                        continue
                    profile = build_resume_profile(parsed)
                    st.session_state["parsed_docs"][parsed.doc_id] = parsed
                    st.session_state["resume_profiles"][parsed.doc_id] = profile
                    assistant.index_document(sid, parsed)
                    ok_count += 1
                except DocumentParseError as exc:
                    st.error(f"Could not parse `{file_obj.name}`: {exc}")
            if ok_count:
                st.success(f"Successfully parsed and indexed {ok_count} resume(s) in session `{sid}`.")

    st.divider()
    st.subheader("Or Load Synthetic Demonstration Resumes")
    st.caption("All bundled samples are 100% fictional and labeled as synthetic demo data.")

    if st.button("Load Synthetic Demo Resumes"):
        resumes_dir = settings.synthetic_resumes_dir
        if not resumes_dir.exists():
            st.error("Synthetic samples directory not found. Run `python scripts/generate_samples.py`.")
        else:
            loaded = 0
            for path in sorted(resumes_dir.glob("*.txt")):
                try:
                    parsed = parse_resume_file(path, seen_hashes=st.session_state["seen_hashes"])
                    if parsed.is_duplicate:
                        continue
                    profile = build_resume_profile(parsed)
                    st.session_state["parsed_docs"][parsed.doc_id] = parsed
                    st.session_state["resume_profiles"][parsed.doc_id] = profile
                    assistant.index_document(sid, parsed)
                    loaded += 1
                except DocumentParseError as exc:
                    st.error(f"Error loading `{path.name}`: {exc}")
            st.success(f"Loaded {loaded} synthetic demo resume(s) into session `{sid}`.")

    profiles = st.session_state["resume_profiles"]
    if profiles:
        st.divider()
        st.subheader(f"Parsed Resumes in Current Session ({len(profiles)})")
        for doc_id, profile in profiles.items():
            with st.expander(f"{profile.filename} ({profile.file_type.upper()} • {profile.word_count} words)"):
                c1, c2, c3 = st.columns(3)
                c1.metric("Technical Skills", len(profile.technical_skills))
                c2.metric("PII Items Redacted", profile.pii_redaction_count)
                c3.metric("Injection Risk", profile.injection_report.risk_level.upper())

                if profile.injection_report.detected:
                    st.warning(profile.injection_report.notes)

                st.markdown("**Extracted Technical Skills**")
                render_skill_chips(profile.technical_skills, variant="neutral")

                if profile.estimated_years_experience is not None:
                    st.caption(f"Estimated Experience: ~{profile.estimated_years_experience:g} years (verify dates manually)")
                if profile.education:
                    st.markdown("**Education**")
                    for edu in profile.education[:4]:
                        st.write(f"- {edu}")
                if profile.certifications:
                    st.markdown("**Certifications**")
                    for cert in profile.certifications[:4]:
                        st.write(f"- {cert}")
