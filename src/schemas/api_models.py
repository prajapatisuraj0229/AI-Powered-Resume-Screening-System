"""FastAPI request and response models."""

from __future__ import annotations

from typing import Any, Dict, List, Optional

from pydantic import BaseModel, Field

from src.schemas.models import (
    BatchMatchResult,
    CandidateMatchResult,
    HybridWeights,
    JobDescriptionProfile,
    RAGAnswer,
    ResumeProfile,
)


class HealthResponse(BaseModel):
    status: str = "ok"
    version: str
    config: Dict[str, Any]


class JDAnalysisRequest(BaseModel):
    text: str = Field(..., min_length=10, max_length=50000)
    title: Optional[str] = Field(default=None, max_length=200)


class MatchRequest(BaseModel):
    resume_text: str = Field(..., min_length=10, max_length=100000)
    resume_filename: str = Field(default="resume.txt", max_length=255)
    job_description_text: str = Field(..., min_length=10, max_length=50000)
    job_title: Optional[str] = Field(default=None, max_length=200)
    weights: Optional[HybridWeights] = None
    use_workflow: bool = True


class SkillGapRequest(BaseModel):
    resume_text: str = Field(..., min_length=10, max_length=100000)
    job_description_text: str = Field(..., min_length=10, max_length=50000)
    job_title: Optional[str] = Field(default=None, max_length=200)


class RAGQuestionRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    doc_id: Optional[str] = Field(default=None, max_length=128)
    question: str = Field(..., min_length=3, max_length=1000)
    job_description_text: Optional[str] = Field(default=None, max_length=50000)
    top_k: int = Field(default=4, ge=1, le=10)


class RAGIndexRequest(BaseModel):
    session_id: str = Field(..., min_length=1, max_length=128)
    resume_text: str = Field(..., min_length=10, max_length=100000)
    filename: str = Field(default="resume.txt", max_length=255)


class ReportExportRequest(BaseModel):
    match_result: CandidateMatchResult
    format: str = Field(default="markdown", pattern="^(json|csv|markdown|pdf)$")


class ErrorResponse(BaseModel):
    error: str
    detail: str
    status_code: int


__all__ = [
    "BatchMatchResult",
    "CandidateMatchResult",
    "ErrorResponse",
    "HealthResponse",
    "JDAnalysisRequest",
    "JobDescriptionProfile",
    "MatchRequest",
    "RAGAnswer",
    "RAGIndexRequest",
    "RAGQuestionRequest",
    "ReportExportRequest",
    "ResumeProfile",
    "SkillGapRequest",
]
