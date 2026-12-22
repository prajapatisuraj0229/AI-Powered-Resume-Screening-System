"""Evidence-based skill gap analysis and grounded resume improvement advisor.

Never recommends fabricating skills, certifications, or experience.
"""

from __future__ import annotations

from typing import Dict, List

from src.nlp.skill_taxonomy import load_taxonomy
from src.schemas.models import ImprovementSuggestion, JobDescriptionProfile, ResumeProfile, SkillGapAnalysis


def build_skill_gap_analysis(
    resume: ResumeProfile,
    jd: JobDescriptionProfile,
) -> SkillGapAnalysis:
    """Compute matched/missing skills and strictly grounded improvement recommendations."""
    taxonomy = load_taxonomy()
    cand_set = set(resume.technical_skills)
    req_set = set(jd.required_skills)
    pref_set = set(jd.preferred_skills)

    matched_req = sorted(cand_set & req_set)
    missing_req = sorted(req_set - cand_set)
    matched_pref = sorted(cand_set & pref_set)
    missing_pref = sorted(pref_set - cand_set)
    additional = sorted(cand_set - req_set - pref_set)

    matched_by_cat: Dict[str, List[str]] = {}
    for skill in sorted(set(matched_req) | set(matched_pref)):
        matched_by_cat.setdefault(taxonomy.category_of(skill), []).append(skill)

    missing_by_cat: Dict[str, List[str]] = {}
    for skill in sorted(set(missing_req) | set(missing_pref)):
        missing_by_cat.setdefault(taxonomy.category_of(skill), []).append(skill)

    # Keyword suggestions: JD keywords not yet explicitly appearing in resume text
    resume_kw_lower = set(resume.keywords)
    resume_text_lower = resume.scoring_text.lower()
    keyword_suggestions = [
        kw for kw in jd.keywords
        if kw not in resume_kw_lower and kw.lower() not in resume_text_lower and len(kw) >= 3
    ][:10]

    suggestions: List[ImprovementSuggestion] = []

    if missing_req:
        top_missing = ", ".join(missing_req[:6])
        suggestions.append(
            ImprovementSuggestion(
                category="missing_evidence",
                priority="high",
                title="Clarify genuine experience with missing required skills",
                suggestion=(
                    f"The following required skills were not detected: {top_missing}. "
                    "Only add them if you genuinely possess hands-on experience; otherwise, "
                    "consider upskilling or highlighting transferable foundations."
                ),
                grounding_note="Do not add skills or certifications you do not genuinely possess.",
            )
        )

    if matched_req:
        # Check if matched skills appear only in skills list rather than experience/projects
        exp_proj_text = f"{resume.sections.get('experience', '')}\n{resume.sections.get('projects', '')}".lower()
        unproven = [s for s in matched_req if s.lower() not in exp_proj_text][:5]
        if unproven:
            suggestions.append(
                ImprovementSuggestion(
                    category="alignment",
                    priority="high",
                    title="Move matched skills into concrete experience or project bullets",
                    suggestion=(
                        f"You list {', '.join(unproven)}, which match this role. "
                        "Add brief evidence of how you actually applied them (problem, action, measurable outcome)."
                    ),
                    grounding_note="Grounded strictly in skills already present in your resume.",
                )
            )

    if not resume.sections.get("summary"):
        suggestions.append(
            ImprovementSuggestion(
                category="formatting",
                priority="medium",
                title="Add a concise, role-aligned summary section",
                suggestion=(
                    "Include a 2-3 sentence professional summary at the top highlighting your "
                    "verified strengths and domain focus relevant to this role."
                ),
                grounding_note="Improves readability for human reviewers without inventing claims.",
            )
        )

    if resume.projects:
        suggestions.append(
            ImprovementSuggestion(
                category="projects",
                priority="medium",
                title="Quantify impact inside existing project descriptions",
                suggestion=(
                    "For your existing projects, specify the exact technologies used, your personal "
                    "contribution, and any verified metric (latency, accuracy, throughput, cost, or time saved)."
                ),
                grounding_note="Refines descriptions of projects already listed in your resume.",
            )
        )
    else:
        suggestions.append(
            ImprovementSuggestion(
                category="projects",
                priority="low",
                title="Add a dedicated Projects section if applicable",
                suggestion=(
                    "If you have completed real personal, academic, or open-source projects, "
                    "list 2-3 concise entries with links/outcomes to strengthen practical evidence."
                ),
                grounding_note="Only include authentic completed work.",
            )
        )

    if keyword_suggestions:
        suggestions.append(
            ImprovementSuggestion(
                category="keywords",
                priority="low",
                title="Review domain terminology alignment",
                suggestion=(
                    f"Terms emphasized in the job description include: {', '.join(keyword_suggestions[:6])}. "
                    "Where they accurately describe your existing work, mirror standard terminology clearly."
                ),
                grounding_note="Terminology alignment only—never misrepresent unrelated work.",
            )
        )

    missing_sections = [s for s in ("experience", "education", "skills") if not resume.sections.get(s)]
    if missing_sections:
        suggestions.append(
            ImprovementSuggestion(
                category="formatting",
                priority="medium",
                title="Use standard section headings",
                suggestion=(
                    f"Standard heading(s) not detected: {', '.join(missing_sections)}. "
                    "Clear headings help both human reviewers and parsing pipelines locate evidence reliably."
                ),
                grounding_note="Structural formatting improvement only.",
            )
        )

    # Experience alignment note
    if jd.min_years_experience is not None and resume.estimated_years_experience is not None:
        if resume.estimated_years_experience >= jd.min_years_experience:
            exp_note = (
                f"Estimated experience (~{resume.estimated_years_experience:g} yrs) meets or exceeds "
                f"the stated ~{jd.min_years_experience:g} yr benchmark (verify dates manually)."
            )
        else:
            exp_note = (
                f"Estimated experience (~{resume.estimated_years_experience:g} yrs) appears below "
                f"the stated ~{jd.min_years_experience:g} yr benchmark; review relevant projects and depth."
            )
    elif jd.min_years_experience is not None:
        exp_note = (
            f"Job description mentions ~{jd.min_years_experience:g}+ years of experience; "
            "clear date ranges were not detected in the resume."
        )
    else:
        exp_note = "No explicit minimum years of experience detected in the job description."

    return SkillGapAnalysis(
        matched_required_skills=matched_req,
        missing_required_skills=missing_req,
        matched_preferred_skills=matched_pref,
        missing_preferred_skills=missing_pref,
        additional_candidate_skills=additional,
        matched_by_category=matched_by_cat,
        missing_by_category=missing_by_cat,
        keyword_suggestions=keyword_suggestions,
        improvement_suggestions=suggestions,
        experience_alignment_note=exp_note,
    )
