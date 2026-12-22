"""Structured Pydantic schemas for the screening pipeline and API."""

from .models import (
    BatchMatchResult,
    CandidateMatchResult,
    EvidenceItem,
    HybridWeights,
    ImprovementSuggestion,
    JobDescriptionProfile,
    ParsedDocument,
    PromptInjectionReport,
    RAGAnswer,
    RetrievedChunk,
    ResumeProfile,
    ScoreBreakdown,
    SkillGapAnalysis,
    WorkflowResult,
)

__all__ = [
    "BatchMatchResult",
    "CandidateMatchResult",
    "EvidenceItem",
    "HybridWeights",
    "ImprovementSuggestion",
    "JobDescriptionProfile",
    "ParsedDocument",
    "PromptInjectionReport",
    "RAGAnswer",
    "RetrievedChunk",
    "ResumeProfile",
    "ScoreBreakdown",
    "SkillGapAnalysis",
    "WorkflowResult",
]
