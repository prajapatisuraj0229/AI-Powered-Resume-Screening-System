"""Pydantic v2 structured output models for NLP, matching, RAG, and LangGraph."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Dict, List, Literal, Optional

from pydantic import BaseModel, Field

RELEVANCE_DISCLAIMER = (
    "This score is an application-specific relevance estimate derived from text, skill, "
    "and evidence overlap. It is NOT an official ATS score, hiring probability, or "
    "automated employment decision. All evaluations require human review."
)


class PromptInjectionReport(BaseModel):
    """Findings from heuristic prompt-injection inspection."""

    detected: bool = False
    risk_level: Literal["none", "low", "medium", "high"] = "none"
    matched_patterns: List[str] = Field(default_factory=list)
    notes: str = "No prompt injection patterns detected."


class ParsedDocument(BaseModel):
    """Result of validating, reading, and hashing an uploaded document."""

    doc_id: str
    filename: str
    file_type: Literal["pdf", "docx", "txt"]
    file_size_bytes: int = Field(ge=0)
    sha256: str
    page_count: int = Field(default=1, ge=0)
    raw_text: str
    cleaned_text: str
    redacted_text: str
    word_count: int = Field(ge=0)
    is_duplicate: bool = False
    duplicate_of: Optional[str] = None
    sections: Dict[str, str] = Field(default_factory=dict)
    injection_report: PromptInjectionReport = Field(default_factory=PromptInjectionReport)
    parsed_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class ResumeProfile(BaseModel):
    """Structured professional profile extracted strictly from job-relevant content.

    Note: Personal identifiers (name, gender, age, photo, religion, ethnicity,
    address, phone, email) are intentionally excluded from scoring representations.
    """

    doc_id: str
    filename: str
    file_type: Literal["pdf", "docx", "txt"]
    word_count: int = Field(ge=0)
    technical_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    skills_by_category: Dict[str, List[str]] = Field(default_factory=dict)
    experience_entries: List[str] = Field(default_factory=list)
    estimated_years_experience: Optional[float] = Field(default=None, ge=0.0, le=60.0)
    projects: List[str] = Field(default_factory=list)
    education: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    keywords: List[str] = Field(default_factory=list)
    sections: Dict[str, str] = Field(default_factory=dict)
    scoring_text: str = ""
    pii_redaction_count: int = Field(default=0, ge=0)
    injection_report: PromptInjectionReport = Field(default_factory=PromptInjectionReport)


class JobDescriptionProfile(BaseModel):
    """Structured job description requirements."""

    jd_id: str
    title: str = "Untitled Role"
    raw_word_count: int = Field(ge=0)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    all_skills: List[str] = Field(default_factory=list)
    skills_by_category: Dict[str, List[str]] = Field(default_factory=dict)
    qualifications: List[str] = Field(default_factory=list)
    responsibilities: List[str] = Field(default_factory=list)
    min_years_experience: Optional[float] = Field(default=None, ge=0.0, le=40.0)
    keywords: List[str] = Field(default_factory=list)
    scoring_text: str = ""
    injection_report: PromptInjectionReport = Field(default_factory=PromptInjectionReport)


class HybridWeights(BaseModel):
    """Configurable weights for hybrid relevance estimation."""

    semantic: float = Field(default=0.45, ge=0.0, le=1.0)
    required_skills: float = Field(default=0.40, ge=0.0, le=1.0)
    evidence: float = Field(default=0.15, ge=0.0, le=1.0)

    def normalized(self) -> "HybridWeights":
        total = self.semantic + self.required_skills + self.evidence
        if total <= 0:
            return HybridWeights()
        return HybridWeights(
            semantic=self.semantic / total,
            required_skills=self.required_skills / total,
            evidence=self.evidence / total,
        )


class EvidenceItem(BaseModel):
    """Evidence excerpt from a resume tied to a specific requirement or skill."""

    requirement: str
    section: str
    excerpt: str
    relevance_score: float = Field(ge=0.0, le=1.0)
    match_type: Literal["exact_skill", "semantic_evidence", "keyword_overlap"]


class ScoreBreakdown(BaseModel):
    """Transparent decomposition of the hybrid relevance estimate."""

    tfidf_cosine: float = Field(ge=0.0, le=1.0)
    semantic_cosine: float = Field(ge=0.0, le=1.0)
    embedding_backend: str
    required_skill_coverage: float = Field(ge=0.0, le=1.0)
    preferred_skill_coverage: float = Field(ge=0.0, le=1.0)
    evidence_score: float = Field(ge=0.0, le=1.0)
    hybrid_relevance_score: float = Field(ge=0.0, le=1.0)
    hybrid_relevance_percent: float = Field(ge=0.0, le=100.0)
    weights_used: HybridWeights


class ImprovementSuggestion(BaseModel):
    """Evidence-grounded resume improvement recommendation (no fabrication)."""

    category: Literal["formatting", "alignment", "keywords", "projects", "missing_evidence"]
    priority: Literal["high", "medium", "low"]
    title: str
    suggestion: str
    grounding_note: str


class SkillGapAnalysis(BaseModel):
    """Detailed comparison of JD requirements vs resume evidence."""

    matched_required_skills: List[str] = Field(default_factory=list)
    missing_required_skills: List[str] = Field(default_factory=list)
    matched_preferred_skills: List[str] = Field(default_factory=list)
    missing_preferred_skills: List[str] = Field(default_factory=list)
    additional_candidate_skills: List[str] = Field(default_factory=list)
    matched_by_category: Dict[str, List[str]] = Field(default_factory=dict)
    missing_by_category: Dict[str, List[str]] = Field(default_factory=dict)
    keyword_suggestions: List[str] = Field(default_factory=list)
    improvement_suggestions: List[ImprovementSuggestion] = Field(default_factory=list)
    experience_alignment_note: str = ""


class CandidateMatchResult(BaseModel):
    """Complete structured match analysis for one resume vs one job description."""

    doc_id: str
    filename: str
    jd_id: str
    jd_title: str
    scores: ScoreBreakdown
    skill_gap: SkillGapAnalysis
    evidence: List[EvidenceItem] = Field(default_factory=list)
    explanation: str
    explanation_source: Literal["deterministic_nlp", "llm_assisted"] = "deterministic_nlp"
    human_review_required: bool = True
    review_flags: List[str] = Field(default_factory=list)
    disclaimer: str = RELEVANCE_DISCLAIMER
    resume_profile: ResumeProfile


class BatchMatchResult(BaseModel):
    """Comparison of multiple resumes against a single job description for human review."""

    jd_profile: JobDescriptionProfile
    results: List[CandidateMatchResult] = Field(default_factory=list)
    skipped_files: List[Dict[str, str]] = Field(default_factory=list)
    human_review_required: bool = True
    disclaimer: str = RELEVANCE_DISCLAIMER


class RetrievedChunk(BaseModel):
    """Single retrieved section chunk from a session-isolated FAISS index."""

    chunk_id: str
    doc_id: str
    section: str
    text: str
    score: float = Field(ge=0.0, le=1.0)


class RAGAnswer(BaseModel):
    """Evidence-grounded answer returned by the Resume Assistant."""

    session_id: str
    doc_id: str
    question: str
    answer: str
    answer_source: Literal["extractive_rag", "llm_rag"] = "extractive_rag"
    citations: List[RetrievedChunk] = Field(default_factory=list)
    missing_information_detected: bool = False
    disclaimer: str = (
        "Answer is grounded strictly in the uploaded resume content for this session."
    )


class WorkflowResult(BaseModel):
    """Final structured output of the 8-node LangGraph screening workflow."""

    workflow_trace: List[str] = Field(default_factory=list)
    parsed_document: ParsedDocument
    resume_profile: ResumeProfile
    jd_profile: JobDescriptionProfile
    match_result: CandidateMatchResult
    human_review_summary: str
    llm_used: bool = False
