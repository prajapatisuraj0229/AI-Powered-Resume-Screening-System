# Changelog

All notable changes to **ai-resume-screening-system** are documented here.

## [2.0.0] — 2026-12-23

Transformed from the original 2018 CodeByte Flask prototype by **Suraj Prajapati**.

### Added
- Hardened document parser supporting PDF (`PyMuPDF`), DOCX (`python-docx`), and TXT with signature checks, size limits, SHA-256 duplicate detection, and guaranteed temp file cleanup.
- Configurable skill taxonomy (`data/skill_taxonomy.json`) and structured NLP extraction (skills, experience, projects, education, certifications, keywords).
- Fairness-aware PII redaction prior to scoring (`src/preprocessing/pii_redactor.py`).
- Prompt-injection heuristic scanner and `<UNTRUSTED_*>` data boundary framing (`src/preprocessing/sanitizer.py`).
- Hybrid semantic matching engine combining TF-IDF cosine similarity, Sentence Transformers (`all-MiniLM-L6-v2` with TF-IDF fallback), required skill coverage, and evidence excerpts.
- 8-node LangGraph screening workflow with Pydantic v2 structured outputs and zero-API-key operation.
- Optional environment-configured LLM provider (`openai_compatible` and local `ollama`) gated by `ALLOW_EXTERNAL_LLM_TRANSMISSION=true`.
- Session-isolated FAISS RAG resume assistant with section-aware chunking, citations, and missing-information detection.
- Evidence-based resume improvement advisor (never recommends fabricated qualifications).
- FastAPI REST backend (`/api/v1/health`, `/resumes/parse`, `/job-descriptions/analyze`, `/match`, `/match/batch`, `/skill-gap`, `/rag/index`, `/rag/ask`, `/rag/session/{id}`, `/reports/export`).
- 8-page Streamlit dashboard for human-in-the-loop review.
- Report exports in JSON, CSV, Markdown, and PDF.
- Clearly labeled synthetic demonstration resumes (TXT, PDF, DOCX) and job descriptions.
- Automated `pytest` suite, synthetic evaluation script, Dockerfile, `docker-compose.yml`, and GitHub Actions CI workflow.

### Security & Removed
- Removed all real candidate resumes from `Original_Resumes/` and third-party firm JDs from `Job_Description/`.
- Removed legacy Flask app with hardcoded credentials, unsalted MD5 hash, debug server, and deprecated Python 3.6/3.7 dependencies.
- Preserved original MIT license (`Copyright (c) 2018 CodeByte`).
