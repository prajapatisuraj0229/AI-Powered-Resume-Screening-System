"""Shared pytest fixtures for AI Resume Screening System tests."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.embeddings.semantic_embedder import SemanticEmbedder


@pytest.fixture
def fast_embedder() -> SemanticEmbedder:
    """Fast deterministic embedder (TF-IDF fallback) for quick unit tests."""
    return SemanticEmbedder(enabled=False)


@pytest.fixture
def sample_jd_text() -> str:
    return """Job Title: Senior Generative AI & NLP Engineer

Summary
Build semantic matching, RAG, and NLP microservices using Python and FastAPI.

Required Skills & Qualifications
- Strong proficiency in Python, SQL, and FastAPI.
- Experience with Natural Language Processing, Machine Learning, and PyTorch.
- Experience with LangChain, LangGraph, FAISS, and Sentence Transformers.
- Experience with Docker, Git, and automated testing (pytest).
- 4+ years of relevant experience.

Preferred Skills
- Kubernetes, AWS, Streamlit, and MLflow.

Responsibilities
- Build evaluation pipelines for semantic matching and RAG.
- Ensure data privacy and prompt injection defense.
"""


@pytest.fixture
def strong_resume_text() -> str:
    return """Alex Demo One
Email: alex.demo@example.com
Phone: +1-555-010-1234
Location: Demo City, Example State
Gender: Not disclosed

Summary
Senior NLP Engineer with 5+ years of experience building RAG and FastAPI systems in Python.

Technical Skills
Python, SQL, FastAPI, Pydantic, Natural Language Processing, Machine Learning, PyTorch, LangChain, LangGraph, FAISS, Sentence Transformers, Hugging Face, Docker, Git, Automated Testing, AWS, Kubernetes, Streamlit

Experience
Senior ML Engineer | Fictional Labs | 2021 - Present
- Built a LangGraph + FAISS RAG pipeline using Sentence Transformers (all-MiniLM-L6-v2) in Python.
- Deployed FastAPI REST APIs with Docker on AWS and Kubernetes with pytest test suites.
- Trained PyTorch NLP classifiers backed by SQL databases.

Projects
- Semantic Resume Retriever: Hybrid TF-IDF and FAISS vector search engine.

Education
M.Sc. in Computer Science | Example University | 2020

Certifications
AWS Certified Machine Learning - Specialty
"""


@pytest.fixture
def weak_resume_text() -> str:
    return """Jordan Demo Two
Email: jordan.demo@example.com

Summary
Frontend developer focused on React and UI design.

Technical Skills
JavaScript, TypeScript, React, Next.js, HTML/CSS, Git

Experience
Frontend Developer | Sample Studio | 2022 - Present
- Built accessible React and TypeScript web pages.

Education
B.A. in Design | Example College | 2021
"""
