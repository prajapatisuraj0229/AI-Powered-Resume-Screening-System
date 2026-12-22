# Upstream Attribution & Independent Contributions

## Upstream Project

- **Project Name**: Automated Resume Screening System (With Dataset)
- **Original Author / Organization**: CodeByte (`@CodeByte`, maintained by Jai Janyani, Abhishek Sharma, Kartik Agarwal)
- **Original Repository**: `https://github.com/JAIJANYANI/Automated-Resume-Screening-System`
- **Original License**: MIT License — `Copyright (c) 2018 CodeByte` (preserved in full in [LICENSE](./LICENSE))

The original repository provided a 2018–2019 educational proof-of-concept Flask web application that parsed resumes and ranked them against job descriptions using `TF-IDF` and `NearestNeighbors`.

## Independently Implemented Enhancements

**Developer & Contributor**: Suraj Prajapati  
**Transformed Repository**: `ai-resume-screening-system` (AI Resume Screening System)

All architectural, NLP, ML, GenAI, security, privacy, API, UI, testing, and documentation components in this version were independently designed and implemented by Suraj Prajapati:

1. **Repository Audit & Modernization**: Replaced EOL Python 3.6/3.7 and deprecated libraries (`PyPDF2==1.26`, `textract`, `gensim.summarization`, `sklearn==0.0`, `Flask==1.1.1`) with maintained Python 3.11+ libraries (`PyMuPDF`, `python-docx`, `scikit-learn`, `sentence-transformers`, `faiss-cpu`, `FastAPI`, `Streamlit`, `LangGraph`, `Pydantic v2`).
2. **Privacy & PII Removal**: Removed all legacy real candidate resumes from `Original_Resumes/` and third-party firm job descriptions, replacing them with clearly labeled synthetic demonstration resumes and job descriptions.
3. **Hardened Document Parsing**: Implemented file extension, magic-byte/content, and upload size validation, SHA-256 duplicate detection, safe temporary file cleanup, and explicit error reporting for unreadable documents.
4. **Fairness-Aware NLP Extraction**: Built a configurable skill taxonomy (`data/skill_taxonomy.json`), structured professional info extraction (skills, experience, projects, education, certifications, keywords), and PII redaction so personal identifiers do not influence relevance scoring.
5. **Hybrid Semantic Matching Engine**: Combined TF-IDF cosine similarity, Sentence Transformer embeddings (`all-MiniLM-L6-v2`), required skill coverage, and experience evidence matching with transparent, configurable weights.
6. **LangGraph Workflow & Optional GenAI**: Implemented an 8-node LangGraph screening workflow with Pydantic structured outputs, prompt-injection detection, untrusted-data framing, and full zero-API-key operation. Optional LLM integration requires explicit environment configuration and consent (`ALLOW_EXTERNAL_LLM_TRANSMISSION=true`).
7. **Session-Isolated FAISS RAG Assistant**: Built section-aware resume chunking, FAISS vector indexing, evidence-grounded Q&A, missing-information detection, and strict session isolation between candidates.
8. **Evidence-Based Resume Improvement Assistant**: Generates actionable feedback grounded strictly in existing resume content without recommending fabricated skills or experience.
9. **FastAPI Backend & 8-Page Streamlit Application**: Built a typed REST API and responsive multi-page Streamlit dashboard designed exclusively for human-in-the-loop review.
10. **Testing, Evaluation & CI**: Added automated unit/integration/security tests, synthetic evaluation benchmarking, and GitHub Actions CI workflow.
