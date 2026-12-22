"""Export match results to JSON, CSV, Markdown, and PDF formats."""

from __future__ import annotations

import csv
import io
import json
from typing import List

from src.schemas.models import CandidateMatchResult


def export_json(result: CandidateMatchResult) -> bytes:
    return json.dumps(result.model_dump(mode="json"), indent=2).encode("utf-8")


def export_batch_csv(results: List[CandidateMatchResult]) -> bytes:
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(
        [
            "filename",
            "jd_title",
            "hybrid_relevance_percent",
            "semantic_cosine",
            "tfidf_cosine",
            "required_skill_coverage",
            "evidence_score",
            "matched_required_skills",
            "missing_required_skills",
            "review_flags",
            "human_review_required",
        ]
    )
    for r in results:
        writer.writerow(
            [
                r.filename,
                r.jd_title,
                f"{r.scores.hybrid_relevance_percent:.2f}",
                f"{r.scores.semantic_cosine:.4f}",
                f"{r.scores.tfidf_cosine:.4f}",
                f"{r.scores.required_skill_coverage:.4f}",
                f"{r.scores.evidence_score:.4f}",
                "; ".join(r.skill_gap.matched_required_skills),
                "; ".join(r.skill_gap.missing_required_skills),
                "; ".join(r.review_flags),
                str(r.human_review_required),
            ]
        )
    return output.getvalue().encode("utf-8")


def export_markdown(result: CandidateMatchResult) -> bytes:
    lines = [
        f"# Resume Match Report — {result.jd_title}",
        "",
        f"**Document**: `{result.filename}`  ",
        f"**Document ID**: `{result.doc_id}`  ",
        f"**Explanation Source**: `{result.explanation_source}`  ",
        f"**Human Review Required**: `Yes`  ",
        "",
        "> **Disclaimer:** " + result.disclaimer,
        "",
        "## Relevance Estimate Breakdown",
        "",
        "| Metric | Value |",
        "| --- | --- |",
        f"| Hybrid Relevance Estimate | **{result.scores.hybrid_relevance_percent:.1f}%** |",
        f"| Semantic Cosine ({result.scores.embedding_backend}) | {result.scores.semantic_cosine:.3f} |",
        f"| TF-IDF Cosine | {result.scores.tfidf_cosine:.3f} |",
        f"| Required Skill Coverage | {result.scores.required_skill_coverage * 100:.1f}% |",
        f"| Preferred Skill Coverage | {result.scores.preferred_skill_coverage * 100:.1f}% |",
        f"| Evidence Score | {result.scores.evidence_score * 100:.1f}% |",
        "",
        "## Explanation",
        "",
        result.explanation,
        "",
        "## Skill Gap Summary",
        "",
        f"- **Matched Required Skills**: {', '.join(result.skill_gap.matched_required_skills) or 'None'}",
        f"- **Missing Required Skills**: {', '.join(result.skill_gap.missing_required_skills) or 'None'}",
        f"- **Matched Preferred Skills**: {', '.join(result.skill_gap.matched_preferred_skills) or 'None'}",
        f"- **Additional Candidate Skills**: {', '.join(result.skill_gap.additional_candidate_skills[:12]) or 'None'}",
        "",
        "## Evidence Excerpts",
        "",
    ]
    if result.evidence:
        for ev in result.evidence[:10]:
            lines.append(f"- **[{ev.section}] `{ev.requirement}`** ({ev.relevance_score:.2f}): {ev.excerpt}")
    else:
        lines.append("- No specific evidence excerpts retrieved.")

    lines.extend(["", "## Grounded Improvement Suggestions", ""])
    for sug in result.skill_gap.improvement_suggestions:
        lines.append(f"- **[{sug.priority.upper()}] {sug.title}**: {sug.suggestion} *(Note: {sug.grounding_note})*")

    if result.review_flags:
        lines.extend(["", "## Review Flags", ""])
        for flag in result.review_flags:
            lines.append(f"- {flag}")

    return "\n".join(lines).encode("utf-8")


def export_pdf(result: CandidateMatchResult) -> bytes:
    """Generate a clean PDF report using ReportLab."""
    from reportlab.lib.pagesizes import letter
    from reportlab.lib.styles import getSampleStyleSheet
    from reportlab.lib.units import inch
    from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=letter,
        leftMargin=0.75 * inch,
        rightMargin=0.75 * inch,
        topMargin=0.75 * inch,
        bottomMargin=0.75 * inch,
    )
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"AI Resume Screening Report: {result.jd_title}", styles["Title"]),
        Spacer(1, 10),
        Paragraph(f"<b>Document:</b> {result.filename} | <b>Hybrid Relevance Estimate:</b> {result.scores.hybrid_relevance_percent:.1f}%", styles["Normal"]),
        Paragraph(f"<b>Semantic Cosine:</b> {result.scores.semantic_cosine:.3f} | <b>TF-IDF Cosine:</b> {result.scores.tfidf_cosine:.3f} | <b>Required Skills:</b> {result.scores.required_skill_coverage * 100:.0f}% | <b>Evidence:</b> {result.scores.evidence_score * 100:.0f}%", styles["Normal"]),
        Spacer(1, 8),
        Paragraph(f"<i>Disclaimer: {result.disclaimer}</i>", styles["Normal"]),
        Spacer(1, 12),
        Paragraph("Explanation", styles["Heading2"]),
        Paragraph(result.explanation, styles["Normal"]),
        Spacer(1, 10),
        Paragraph("Skill Gap Summary", styles["Heading2"]),
        Paragraph(f"<b>Matched Required:</b> {', '.join(result.skill_gap.matched_required_skills) or 'None'}", styles["Normal"]),
        Paragraph(f"<b>Missing Required:</b> {', '.join(result.skill_gap.missing_required_skills) or 'None'}", styles["Normal"]),
        Spacer(1, 10),
        Paragraph("Evidence Excerpts", styles["Heading2"]),
    ]
    for ev in result.evidence[:8]:
        safe_excerpt = ev.excerpt.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
        story.append(Paragraph(f"• <b>[{ev.section}] {ev.requirement}</b>: {safe_excerpt}", styles["Normal"]))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Grounded Improvement Suggestions", styles["Heading2"]))
    for sug in result.skill_gap.improvement_suggestions[:5]:
        story.append(Paragraph(f"• <b>[{sug.priority.upper()}] {sug.title}</b>: {sug.suggestion}", styles["Normal"]))

    doc.build(story)
    return buffer.getvalue()
