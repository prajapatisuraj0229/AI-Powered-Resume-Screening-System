"""Tests for NLP skill extraction, JD analysis, and structured profiles."""

from __future__ import annotations

from src.nlp.info_extractor import build_resume_profile
from src.nlp.jd_analyzer import analyze_job_description
from src.nlp.skill_extractor import extract_skills
from src.parsers.document_parser import parse_resume_text


def test_extract_skills_aliases_and_symbols():
    text = "Experience with Python3, C++, C#, Node.js, Postgres, k8s, scikit-learn, and LLMs."
    tech, _, by_cat = extract_skills(text)
    for expected in ("Python", "C++", "C#", "Node.js", "PostgreSQL", "Kubernetes", "Scikit-Learn", "Generative AI"):
        assert expected in tech, f"Missing {expected} in {tech}"
    assert "programming_languages" in by_cat


def test_build_resume_profile_structured_fields(strong_resume_text: str):
    parsed = parse_resume_text(strong_resume_text, filename="strong.txt")
    profile = build_resume_profile(parsed)

    assert "Python" in profile.technical_skills
    assert "LangGraph" in profile.technical_skills
    assert "FAISS" in profile.technical_skills
    assert len(profile.experience_entries) >= 2
    assert len(profile.education) >= 1
    assert len(profile.certifications) >= 1
    assert profile.estimated_years_experience is not None
    assert profile.estimated_years_experience >= 4
    assert profile.pii_redaction_count >= 2


def test_jd_analyzer_required_vs_preferred(sample_jd_text: str):
    jd = analyze_job_description(sample_jd_text)
    assert "Senior Generative AI & NLP Engineer" in jd.title
    assert "Python" in jd.required_skills
    assert "FastAPI" in jd.required_skills
    assert "FAISS" in jd.required_skills
    assert "Kubernetes" in jd.preferred_skills or "AWS" in jd.preferred_skills
    assert jd.min_years_experience == 4.0
