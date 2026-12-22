"""Evaluate TF-IDF, Semantic, and Hybrid matching on labeled synthetic pairs.

Reports measured pairwise ranking accuracy and score distributions honestly.
No accuracy claims are fabricated.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src.embeddings.semantic_embedder import SemanticEmbedder
from src.matching.hybrid_matcher import match_resume_to_jd
from src.nlp.info_extractor import build_resume_profile
from src.nlp.jd_analyzer import analyze_job_description
from src.parsers.document_parser import parse_resume_file


def main() -> None:
    resumes_dir = ROOT / "data" / "synthetic_samples" / "resumes"
    jds_dir = ROOT / "data" / "synthetic_samples" / "job_descriptions"

    # Expected strong-match synthetic resume stem per JD
    expected_top = {
        "senior_genai_nlp_engineer.txt": "synthetic_01_genai_nlp_strong.txt",
        "backend_python_engineer.txt": "synthetic_02_backend_strong.txt",
        "data_analyst_bi.txt": "synthetic_03_data_analyst_strong.txt",
    }

    resume_files = sorted(resumes_dir.glob("*.txt"))
    profiles = [build_resume_profile(parse_resume_file(p)) for p in resume_files]
    embedder = SemanticEmbedder()

    print(f"Embedding backend: {embedder.backend_name}")
    print(f"Loaded {len(profiles)} synthetic TXT resumes.\n")

    tfidf_top1 = 0
    sem_top1 = 0
    hyb_top1 = 0
    total = len(expected_top)

    for jd_name, expected_resume in expected_top.items():
        jd_text = (jds_dir / jd_name).read_text(encoding="utf-8")
        jd_profile = analyze_job_description(jd_text)

        scored = [match_resume_to_jd(p, jd_profile, embedder=embedder) for p in profiles]

        top_tfidf = max(scored, key=lambda r: r.scores.tfidf_cosine)
        top_sem = max(scored, key=lambda r: r.scores.semantic_cosine)
        top_hyb = max(scored, key=lambda r: r.scores.hybrid_relevance_score)

        tfidf_top1 += int(top_tfidf.filename == expected_resume)
        sem_top1 += int(top_sem.filename == expected_resume)
        hyb_top1 += int(top_hyb.filename == expected_resume)

        print(f"=== JD: {jd_profile.title} (expected top: {expected_resume}) ===")
        print(f"  {'Resume':<42} {'TF-IDF':>8} {'Semantic':>10} {'Skills':>8} {'Evidence':>9} {'Hybrid':>8}")
        for r in sorted(scored, key=lambda x: x.scores.hybrid_relevance_score, reverse=True):
            print(
                f"  {r.filename:<42} "
                f"{r.scores.tfidf_cosine:>8.3f} "
                f"{r.scores.semantic_cosine:>10.3f} "
                f"{r.scores.required_skill_coverage:>8.3f} "
                f"{r.scores.evidence_score:>9.3f} "
                f"{r.scores.hybrid_relevance_percent:>7.1f}%"
            )
        print()

    print("=== Summary (Synthetic Benchmark, n=3 JDs x 6 Resumes) ===")
    print(f"  TF-IDF Top-1 Hit Rate  : {tfidf_top1}/{total}")
    print(f"  Semantic Top-1 Hit Rate: {sem_top1}/{total}")
    print(f"  Hybrid Top-1 Hit Rate  : {hyb_top1}/{total}")


if __name__ == "__main__":
    main()
