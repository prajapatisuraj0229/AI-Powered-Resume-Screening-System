"""Reusable UI styling, badges, charts, and responsible-AI banners."""

from __future__ import annotations

from typing import List

import plotly.graph_objects as go
import streamlit as st

from src.schemas.models import RELEVANCE_DISCLAIMER, ScoreBreakdown


def inject_custom_css() -> None:
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 1.8rem;
            padding-bottom: 2.5rem;
            max-width: 1200px;
        }
        .hero-card {
            background: linear-gradient(135deg, #0f172a 0%, #1e293b 55%, #1d4ed8 100%);
            color: #f8fafc;
            padding: 1.6rem 2rem;
            border-radius: 14px;
            margin-bottom: 1.25rem;
            box-shadow: 0 8px 24px rgba(15, 23, 42, 0.14);
        }
        .hero-card h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.9rem;
            font-weight: 700;
            color: #ffffff;
        }
        .hero-card p {
            margin: 0;
            color: #e2e8f0;
            font-size: 0.98rem;
        }
        .skill-chip {
            display: inline-block;
            padding: 0.22rem 0.65rem;
            margin: 0.18rem 0.25rem 0.18rem 0;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 500;
        }
        .chip-matched {
            background: #dcfce7;
            color: #166534;
            border: 1px solid #86efac;
        }
        .chip-missing {
            background: #fee2e2;
            color: #991b1b;
            border: 1px solid #fca5a5;
        }
        .chip-neutral {
            background: #e0f2fe;
            color: #075985;
            border: 1px solid #7dd3fc;
        }
        .chip-warn {
            background: #fef3c7;
            color: #92400e;
            border: 1px solid #fcd34d;
        }
        .notice-box {
            background: #f8fafc;
            border-left: 4px solid #2563eb;
            padding: 0.8rem 1rem;
            border-radius: 6px;
            font-size: 0.88rem;
            color: #334155;
            margin: 0.75rem 0;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_disclaimer() -> None:
    st.markdown(
        f'<div class="notice-box"><strong>Responsible AI Notice:</strong> {RELEVANCE_DISCLAIMER}</div>',
        unsafe_allow_html=True,
    )


def render_skill_chips(skills: List[str], variant: str = "neutral") -> None:
    if not skills:
        st.caption("None detected.")
        return
    cls_map = {
        "matched": "chip-matched",
        "missing": "chip-missing",
        "neutral": "chip-neutral",
        "warn": "chip-warn",
    }
    cls = cls_map.get(variant, "chip-neutral")
    html = "".join(f'<span class="skill-chip {cls}">{s}</span>' for s in skills)
    st.markdown(html, unsafe_allow_html=True)


def render_score_chart(scores: ScoreBreakdown) -> None:
    labels = ["Hybrid Relevance", "Semantic Cosine", "TF-IDF Cosine", "Required Skills", "Evidence"]
    values = [
        scores.hybrid_relevance_score * 100,
        scores.semantic_cosine * 100,
        scores.tfidf_cosine * 100,
        scores.required_skill_coverage * 100,
        scores.evidence_score * 100,
    ]
    colors = ["#1d4ed8", "#2563eb", "#64748b", "#059669", "#7c3aed"]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=values,
            marker_color=colors,
            text=[f"{v:.1f}%" for v in values],
            textposition="outside",
        )
    )
    fig.update_layout(
        yaxis=dict(range=[0, 112], title="Score (%)"),
        height=310,
        margin=dict(l=20, r=20, t=24, b=20),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True)
