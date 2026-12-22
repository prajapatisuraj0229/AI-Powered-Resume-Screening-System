"""REST API routes for parsing, matching, batch comparison, skill gaps, RAG, and export."""

from __future__ import annotations

from typing import Dict, List, Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import Response

from api.dependencies import verify_api_key
from src import __version__
from src.agents.workflow import run_screening_workflow
from src.config import get_settings
from src.matching.hybrid_matcher import match_batch, match_resume_to_jd
from src.matching.improvement_advisor import build_skill_gap_analysis
from src.nlp.info_extractor import build_resume_profile
from src.nlp.jd_analyzer import analyze_job_description
from src.parsers.document_parser import DocumentParseError, parse_resume_bytes, parse_resume_text
from src.parsers.jd_parser import parse_jd_text
from src.rag.assistant import get_rag_assistant
from src.schemas.api_models import (
    BatchMatchResult,
    CandidateMatchResult,
    HealthResponse,
    JDAnalysisRequest,
    JobDescriptionProfile,
    MatchRequest,
    RAGAnswer,
    RAGIndexRequest,
    RAGQuestionRequest,
    ReportExportRequest,
    ResumeProfile,
    SkillGapRequest,
)
from src.schemas.models import HybridWeights, SkillGapAnalysis
from src.utils.report_generator import export_batch_csv, export_json, export_markdown, export_pdf

router = APIRouter(dependencies=[Depends(verify_api_key)])


@router.get("/health", response_model=HealthResponse, tags=["System"])
def health_check() -> HealthResponse:
    """Service health and sanitized non-secret configuration summary."""
    settings = get_settings()
    return HealthResponse(
        status="ok",
        version=__version__,
        config=settings.sanitized_summary(),
    )


@router.post("/resumes/parse", response_model=ResumeProfile, tags=["Resumes"])
async def parse_resume_endpoint(file: UploadFile = File(...)) -> ResumeProfile:
    """Upload and parse a PDF, DOCX, or TXT resume with validation and PII redaction."""
    content = await file.read()
    try:
        parsed = parse_resume_bytes(file.filename or "resume.txt", content)
    except DocumentParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return build_resume_profile(parsed)


@router.post("/job-descriptions/analyze", response_model=JobDescriptionProfile, tags=["Job Descriptions"])
def analyze_jd_endpoint(payload: JDAnalysisRequest) -> JobDescriptionProfile:
    """Extract required skills, preferred skills, qualifications, and keywords from a JD."""
    try:
        cleaned = parse_jd_text(payload.text)
    except DocumentParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    return analyze_job_description(cleaned, title=payload.title)


@router.post("/match", response_model=CandidateMatchResult, tags=["Matching"])
def match_text_endpoint(payload: MatchRequest) -> CandidateMatchResult:
    """Match a resume against a job description via the LangGraph workflow or direct engine."""
    try:
        if payload.use_workflow:
            workflow_res = run_screening_workflow(
                job_description_text=payload.job_description_text,
                resume_text=payload.resume_text,
                resume_filename=payload.resume_filename,
                job_title=payload.job_title,
                weights=payload.weights,
            )
            return workflow_res.match_result

        parsed = parse_resume_text(payload.resume_text, filename=payload.resume_filename)
        resume_profile = build_resume_profile(parsed)
        jd_profile = analyze_job_description(payload.job_description_text, title=payload.job_title)
        return match_resume_to_jd(resume_profile, jd_profile, weights=payload.weights)
    except DocumentParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc


@router.post("/match/batch", response_model=BatchMatchResult, tags=["Matching"])
async def match_batch_endpoint(
    files: List[UploadFile] = File(...),
    job_description_text: str = Form(...),
    job_title: Optional[str] = Form(default=None),
    weight_semantic: float = Form(default=0.45, ge=0.0, le=1.0),
    weight_required_skills: float = Form(default=0.40, ge=0.0, le=1.0),
    weight_evidence: float = Form(default=0.15, ge=0.0, le=1.0),
) -> BatchMatchResult:
    """Compare multiple uploaded resumes against one job description for human review."""
    settings = get_settings()
    if len(files) > settings.max_batch_files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Batch upload exceeds limit of {settings.max_batch_files} files.",
        )
    try:
        jd_cleaned = parse_jd_text(job_description_text)
    except DocumentParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    jd_profile = analyze_job_description(jd_cleaned, title=job_title)
    seen_hashes: Dict[str, str] = {}
    profiles: List[ResumeProfile] = []
    skipped: List[Dict[str, str]] = []

    for upload in files:
        content = await upload.read()
        fname = upload.filename or "unnamed"
        try:
            parsed = parse_resume_bytes(fname, content, seen_hashes=seen_hashes)
            if parsed.is_duplicate:
                skipped.append({"filename": parsed.filename, "reason": f"Duplicate of {parsed.duplicate_of}"})
                continue
            profiles.append(build_resume_profile(parsed))
        except DocumentParseError as exc:
            skipped.append({"filename": fname, "reason": str(exc)})

    if not profiles:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="No readable resumes could be parsed from the uploaded files.",
        )

    weights = HybridWeights(
        semantic=weight_semantic,
        required_skills=weight_required_skills,
        evidence=weight_evidence,
    )
    return match_batch(profiles, jd_profile, weights=weights, skipped_files=skipped)


@router.post("/skill-gap", response_model=SkillGapAnalysis, tags=["Skill Gap"])
def skill_gap_endpoint(payload: SkillGapRequest) -> SkillGapAnalysis:
    """Return matched/missing skills and grounded resume improvement suggestions."""
    try:
        parsed = parse_resume_text(payload.resume_text)
        jd_cleaned = parse_jd_text(payload.job_description_text)
    except DocumentParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    profile = build_resume_profile(parsed)
    jd = analyze_job_description(jd_cleaned, title=payload.job_title)
    return build_skill_gap_analysis(profile, jd)


@router.post("/rag/index", tags=["RAG Assistant"])
def rag_index_endpoint(payload: RAGIndexRequest) -> Dict[str, object]:
    """Index a resume inside an isolated session namespace."""
    try:
        parsed = parse_resume_text(payload.resume_text, filename=payload.filename)
    except DocumentParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc
    assistant = get_rag_assistant()
    chunks_indexed = assistant.index_document(payload.session_id, parsed)
    return {
        "session_id": payload.session_id,
        "doc_id": parsed.doc_id,
        "filename": parsed.filename,
        "chunks_indexed": chunks_indexed,
    }


@router.post("/rag/ask", response_model=RAGAnswer, tags=["RAG Assistant"])
def rag_ask_endpoint(payload: RAGQuestionRequest) -> RAGAnswer:
    """Ask an evidence-grounded question about a resume indexed in the caller's session."""
    assistant = get_rag_assistant()
    return assistant.answer_question(
        session_id=payload.session_id,
        question=payload.question,
        doc_id=payload.doc_id,
        job_description_text=payload.job_description_text,
        top_k=payload.top_k,
    )


@router.delete("/rag/session/{session_id}", tags=["RAG Assistant"])
def rag_clear_session_endpoint(session_id: str) -> Dict[str, str]:
    """Delete all indexed resume chunks for a session."""
    assistant = get_rag_assistant()
    assistant.clear_session(session_id)
    return {"status": "cleared", "session_id": session_id}


@router.post("/reports/export", tags=["Reports"])
def export_report_endpoint(payload: ReportExportRequest) -> Response:
    """Export a single match result to JSON, CSV, Markdown, or PDF."""
    fmt = payload.format.lower()
    stem = payload.match_result.filename.rsplit(".", 1)[0]
    if fmt == "json":
        return Response(
            content=export_json(payload.match_result),
            media_type="application/json",
            headers={"Content-Disposition": f'attachment; filename="{stem}_report.json"'},
        )
    if fmt == "csv":
        return Response(
            content=export_batch_csv([payload.match_result]),
            media_type="text/csv",
            headers={"Content-Disposition": f'attachment; filename="{stem}_report.csv"'},
        )
    if fmt == "pdf":
        return Response(
            content=export_pdf(payload.match_result),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{stem}_report.pdf"'},
        )
    return Response(
        content=export_markdown(payload.match_result),
        media_type="text/markdown",
        headers={"Content-Disposition": f'attachment; filename="{stem}_report.md"'},
    )
