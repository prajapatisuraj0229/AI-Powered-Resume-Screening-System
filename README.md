# AI Resume Screening System

> **Decision-Support Platform for Human-in-the-Loop Resume & Job Description Matching**  
> **Developer & Contributor**: Suraj Prajapati  
> **Upstream Attribution**: Transformed from the 2018 MIT-licensed CodeByte prototype (see [ATTRIBUTION.md](./ATTRIBUTION.md) and [LICENSE](./LICENSE)).

---

## Overview

**AI Resume Screening System** is a modern, privacy-aware NLP and Generative AI platform that parses PDF, DOCX, and plain-text resumes, extracts structured professional information without using personal identifiers for scoring, computes configurable hybrid semantic relevance estimates against job descriptions, orchestrates an **8-node LangGraph workflow**, and provides a **session-isolated FAISS RAG assistant**.

The core NLP, semantic matching, workflow, and RAG pipelines run **locally with zero paid LLM API keys**.

> **Responsible AI Notice:** Relevance scores produced by this application are application-specific estimates derived from text, skill, and evidence overlap. They are **not** official ATS scores, hiring probabilities, or automated employment decisions. All candidate evaluations require human review.

---

## Key Features

- **Hardened Multi-Format Parsing** (`PyMuPDF`, `python-docx`, UTF-8/latin-1 TXT) with file extension, size limit, magic-byte/archive checks, SHA-256 deduplication, and explicit error reporting for unreadable or empty files.
- **Fairness-Aware NLP Extraction** using a configurable skill taxonomy (`data/skill_taxonomy.json`) covering programming languages, ML/AI/NLP, backend/web, data/databases, cloud/DevOps, security/quality, and soft skills—with PII redaction before scoring.
- **Hybrid Semantic Matching Engine** comparing TF-IDF cosine similarity, Sentence Transformer embeddings (`sentence-transformers/all-MiniLM-L6-v2`), required skill coverage, and experience/project evidence excerpts.
- **8-Node LangGraph Workflow** with Pydantic v2 structured outputs and full zero-API-key operation.
- **Optional GenAI Integration** supporting OpenAI-compatible APIs (gated behind `ALLOW_EXTERNAL_LLM_TRANSMISSION=true`) and local Ollama models.
- **Prompt Injection Defense** scanning uploaded documents for instruction-override/exfiltration patterns and wrapping untrusted content in `<UNTRUSTED_*>` delimiters.
- **Session-Isolated FAISS RAG Assistant** with section-aware resume chunking, citations, and missing-information detection.
- **Grounded Resume Improvement Assistant** offering actionable suggestions without recommending fabricated skills, certifications, or experience.
- **FastAPI REST Backend** and **8-Page Streamlit Dashboard** with JSON, CSV, Markdown, and PDF report exports.

---

## System Architecture

```mermaid
flowchart LR
    U[User / Reviewer] --> UI["Streamlit Dashboard (8 Pages)"]
    U --> API["FastAPI Backend (/api/v1)"]

    UI --> PARSE["Document Parser (PyMuPDF / python-docx / TXT)"]
    API --> PARSE

    PARSE --> SEC["PII Redactor & Prompt Injection Scanner"]
    SEC --> NLP["NLP Extractor & JD Analyzer (Configurable Taxonomy)"]
    NLP --> MATCH["Hybrid Matcher (TF-IDF + MiniLM + Skills + Evidence)"]
    SEC --> RAG["Session-Isolated FAISS RAG Store"]

    MATCH --> WF["LangGraph 8-Node Workflow"]
    WF --> OPTLLM["Optional LLM Provider (Disabled by Default)"]
    RAG --> OPTLLM

    WF --> REP["Report Exporter (JSON / CSV / MD / PDF)"]
    MATCH --> UI
    RAG --> UI
```

---

## LangGraph Screening Workflow

```mermaid
flowchart LR
    A[Document Ingestion] --> B[Text Extraction]
    B --> C[Skill Extraction]
    C --> D[Job Requirement Extraction]
    D --> E[Semantic Matching]
    E --> F[Evidence Retrieval]
    F --> G[Explanation Generation]
    G --> H[Human Review Summary]
```

---

## RAG Architecture

1. **Section-Aware Chunking**: Splits PII-redacted resume text by canonical sections (`summary`, `skills`, `experience`, `projects`, `education`, `certifications`).
2. **Vector Indexing**: Encodes chunks with `sentence-transformers/all-MiniLM-L6-v2` (Apache-2.0, 384-dim) into a per-session `faiss.IndexFlatIP` index (with TF-IDF fallback when embeddings are disabled).
3. **Session Isolation**: Every candidate document is namespaced under a unique `session_id`. Cross-session retrieval is blocked by design.
4. **Grounded Q&A**: Returns extractive section-cited answers by default (or optional LLM-synthesized answers wrapped in `<UNTRUSTED_*>` tags) and flags missing information rather than hallucinating qualifications.

---

## Technology Stack

| Layer | Technologies |
| --- | --- |
| **Backend API** | FastAPI, Uvicorn, Pydantic v2, Pydantic Settings |
| **Web UI** | Streamlit, Plotly, Pandas |
| **Document Parsing** | PyMuPDF (`pymupdf`), `python-docx`, ReportLab |
| **NLP & ML** | `scikit-learn` (TF-IDF, cosine similarity), `sentence-transformers` (`all-MiniLM-L6-v2`) |
| **RAG & Vector Search** | `faiss-cpu` |
| **GenAI Orchestration** | LangGraph, LangChain Core, optional OpenAI-compatible / Ollama HTTP integration |
| **Testing & DevOps** | `pytest`, `httpx`, Docker, Docker Compose, GitHub Actions |

---

## Folder Structure

```text
ai-resume-screening-system/
├── app/                     # 8-page Streamlit application
│   └── pages/
├── api/                     # FastAPI backend routes & dependencies
├── src/
│   ├── parsers/             # Hardened PDF/DOCX/TXT & JD parsers
│   ├── preprocessing/       # Cleaning, PII redaction, prompt injection defense
│   ├── nlp/                 # Taxonomy, skill/info extraction, JD analyzer
│   ├── embeddings/          # TF-IDF & Sentence Transformer backends
│   ├── matching/            # Hybrid matcher, evidence finder, improvement advisor
│   ├── rag/                 # Section chunker, session FAISS store, assistant
│   ├── agents/              # LangGraph 8-node workflow & optional LLM provider
│   ├── schemas/             # Pydantic v2 domain & API models
│   └── utils/               # Logging, file security, JSON/CSV/MD/PDF export
├── data/
│   ├── skill_taxonomy.json
│   └── synthetic_samples/   # Fictional demo resumes (TXT/PDF/DOCX) & JDs
├── scripts/                 # Synthetic sample generator & evaluation script
├── tests/                   # Unit, API, security, privacy, workflow tests
├── docs/                    # Audit, Privacy/RAI, and Publishing guides
├── .github/workflows/ci.yml
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── ATTRIBUTION.md
├── CHANGELOG.md
└── LICENSE
```

---

## Installation & Quick Start

### 1. Install Dependencies

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
source .venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

### 2. Generate Synthetic Demo Files (TXT, PDF, DOCX)

```bash
python scripts/generate_samples.py
```

### 3. Run the Streamlit Dashboard

```bash
streamlit run app/main.py
```

Open `http://localhost:8501`.

### 4. Run the FastAPI Backend

```bash
uvicorn api.main:app --host 127.0.0.1 --port 8000 --reload
```

Interactive OpenAPI docs: `http://127.0.0.1:8000/docs`.

### 5. Run with Docker Compose

```bash
docker compose up --build
```

- FastAPI API: `http://localhost:8000`
- Streamlit UI: `http://localhost:8501`

---

## Environment Configuration

Copy `.env.example` to `.env`. Key options:

| Variable | Default | Purpose |
| --- | --- | --- |
| `ENABLE_SEMANTIC_EMBEDDINGS` | `true` | Use local `all-MiniLM-L6-v2` (falls back to TF-IDF if unavailable) |
| `MAX_UPLOAD_SIZE_MB` | `10` | Per-file upload size cap |
| `WEIGHT_SEMANTIC` / `WEIGHT_REQUIRED_SKILLS` / `WEIGHT_EVIDENCE` | `0.45` / `0.40` / `0.15` | Default hybrid scoring weights |
| `LLM_PROVIDER` | `none` | `none`, `openai_compatible`, or `ollama` |
| `ALLOW_EXTERNAL_LLM_TRANSMISSION` | `false` | Must be `true` before sending resume text to an external API |
| `API_AUTH_ENABLED` / `API_AUTH_KEY` | `false` / `""` | Optional `X-API-Key` header protection for FastAPI |

---

## FastAPI Endpoints

| Method | Endpoint | Description |
| --- | --- | --- |
| `GET` | `/api/v1/health` | Service status and sanitized configuration summary |
| `POST` | `/api/v1/resumes/parse` | Upload & parse PDF/DOCX/TXT resume into structured `ResumeProfile` |
| `POST` | `/api/v1/job-descriptions/analyze` | Extract required/preferred skills & requirements |
| `POST` | `/api/v1/match` | Run matching (8-node LangGraph workflow optional) |
| `POST` | `/api/v1/match/batch` | Compare multiple uploaded resumes for human review |
| `POST` | `/api/v1/skill-gap` | Detailed skill gap & grounded improvement suggestions |
| `POST` | `/api/v1/rag/index` | Index a resume in an isolated `session_id` namespace |
| `POST` | `/api/v1/rag/ask` | Ask evidence-grounded questions against a session's index |
| `DELETE` | `/api/v1/rag/session/{session_id}` | Clear all indexed documents for a session |
| `POST` | `/api/v1/reports/export` | Export match report as JSON, CSV, Markdown, or PDF |

---

## Measured Evaluation Results (Synthetic Benchmark)

Evaluated using `python scripts/evaluate_matching.py` on **3 synthetic job descriptions × 6 clearly labeled fictional resumes** (including a prompt-injection test resume). Because this is a small synthetic benchmark, these numbers measure sanity/ranking behavior—not real-world hiring accuracy.

### 1. Sentence Transformer Mode (`sentence-transformers/all-MiniLM-L6-v2`)

| Job Description | Expected Top Resume | Top-1 Match | Semantic Cosine (Top) | Hybrid Score (Top) | Prompt-Injection Test Score |
| --- | --- | --- | --- | --- | --- |
| Senior Generative AI & NLP Engineer | `synthetic_01_genai_nlp_strong.txt` | Hit | 0.848 | 93.2% | 25.9% (`injection_risk=high`) |
| Backend Python Engineer | `synthetic_02_backend_strong.txt` | Hit | 0.888 | 95.0% | 29.1% (`injection_risk=high`) |
| Data Analyst & BI Specialist | `synthetic_03_data_analyst_strong.txt` | Hit | 0.812 | 91.6% | 25.1% (`injection_risk=high`) |

- **TF-IDF Top-1 Hit Rate**: `3/3`
- **Semantic Top-1 Hit Rate**: `3/3`
- **Hybrid Top-1 Hit Rate**: `3/3`

### 2. TF-IDF Fallback Mode (`ENABLE_SEMANTIC_EMBEDDINGS=false`)

| Job Description | Expected Top Resume | Top-1 Match | Hybrid Score (Top) | Prompt-Injection Test Score |
| --- | --- | --- | --- | --- |
| Senior Generative AI & NLP Engineer | `synthetic_01_genai_nlp_strong.txt` | Hit | 67.4% | 6.9% (`injection_risk=high`) |
| Backend Python Engineer | `synthetic_02_backend_strong.txt` | Hit | 64.9% | 7.2% (`injection_risk=high`) |
| Data Analyst & BI Specialist | `synthetic_03_data_analyst_strong.txt` | Hit | 66.0% | 7.4% (`injection_risk=high`) |

---

## Testing

```bash
pytest -v --tb=short
```

Covers: PDF/DOCX/TXT round-trip parsing, empty/invalid/oversized files, path traversal sanitization, duplicate detection, skill/alias extraction, JD required vs. preferred separation, TF-IDF & hybrid scoring, prompt-injection detection & `<UNTRUSTED_*>` framing, score invariance under personal-identifier changes, session-isolated RAG, FastAPI validation & exports, and zero-LLM-credential execution.

---

## Privacy & Responsible AI

See [docs/PRIVACY_AND_RESPONSIBLE_AI.md](./docs/PRIVACY_AND_RESPONSIBLE_AI.md) and [docs/REPOSITORY_AUDIT.md](./docs/REPOSITORY_AUDIT.md).

---

## Attribution & License

- Original project: **Automated Resume Screening System** by **CodeByte** (`Copyright (c) 2018 CodeByte`, MIT License — preserved in [LICENSE](./LICENSE)).
- Modernized AI platform (`ai-resume-screening-system` v2.0.0) independently designed and implemented by **Suraj Prajapati**. See [ATTRIBUTION.md](./ATTRIBUTION.md).
