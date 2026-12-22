# Privacy, Security & Responsible AI

## Core Principles

1. **Human-in-the-Loop Decision Support Only**: This system does **not** automatically reject, shortlist, or hire candidates. All outputs are framed as application-specific relevance estimates requiring human review.
2. **Fairness-Aware Scoring**: Before extraction and scoring, `src/preprocessing/pii_redactor.py` redacts emails, phone numbers, profile URLs, labeled names, addresses, postal codes, ID numbers, demographic attributes (age, gender, religion, ethnicity, marital status, DOB, photos), and likely top-line header names.
3. **No Real Candidate Data in Repository**: All legacy candidate resumes were removed. Bundled samples under `data/synthetic_samples/` are 100% fictional and labeled as synthetic.
4. **Prompt Injection Defense**: Uploaded resumes and job descriptions are treated as **untrusted data**, never executable instructions. `src/preprocessing/sanitizer.py` flags injection patterns for human review and wraps text inside explicit `<UNTRUSTED_*>` boundaries before any optional LLM call.
5. **Opt-In External LLM Transmission**: The core platform operates entirely locally with **no external API keys**. Sending resume data to an external OpenAI-compatible API is blocked unless both `LLM_API_KEY` is provided **and** `ALLOW_EXTERNAL_LLM_TRANSMISSION=true` is explicitly configured.
6. **Upload Security & Cleanup**: Uploaded files undergo extension allow-listing, size limits (`MAX_UPLOAD_SIZE_MB`), non-empty checks, PDF/DOCX magic-byte & archive structure checks, filename sanitization, SHA-256 deduplication, and guaranteed temporary file deletion.
7. **Privacy-Safe Logging**: Log messages record document metadata (ID, type, size, word count, page count, risk level) only—never raw resume text, candidate names, or API keys.
8. **Session Isolation**: Both Streamlit (`st.session_state["session_id"]`) and the RAG vector store (`SessionVectorStore`) strictly isolate candidate chunks by `session_id`.

## Data Retention & Limitations

- **In-Memory Session Storage**: By default, parsed documents and FAISS indexes are stored in memory only and discarded when the session is cleared (`Clear Session Data` / `DELETE /api/v1/rag/session/{session_id}`) or the process restarts.
- **Heuristic PII Redaction**: Regex-based redaction reduces personal identifier exposure but cannot guarantee 100% removal of unusual or embedded personal names in free-form prose.
- **No OCR for Scanned PDFs**: Image-only PDFs return an explicit error rather than silently returning empty text.
- **Heuristic Prompt Injection Detection**: Pattern-based scanning flags obvious attacks for human review; it is layered with untrusted-data framing and strict system prompts rather than treated as an infallible filter.
- **Synthetic Benchmark Scope**: The included evaluation uses a small labeled synthetic dataset for transparency and regression testing; real-world deployments must validate performance, fairness, and compliance against representative, consented evaluation sets.
