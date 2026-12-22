"""FastAPI endpoint integration and validation tests."""

from __future__ import annotations

from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_endpoint_no_secrets():
    resp = client.get("/api/v1/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert "llm_api_key" not in str(data).lower()


def test_parse_resume_endpoint_and_validation(strong_resume_text: str):
    ok = client.post(
        "/api/v1/resumes/parse",
        files={"file": ("demo.txt", strong_resume_text.encode("utf-8"), "text/plain")},
    )
    assert ok.status_code == 200
    assert "Python" in ok.json()["technical_skills"]

    bad = client.post(
        "/api/v1/resumes/parse",
        files={"file": ("bad.exe", b"MZ1234", "application/octet-stream")},
    )
    assert bad.status_code == 400


def test_jd_analyze_match_and_export(sample_jd_text: str, strong_resume_text: str):
    jd_resp = client.post("/api/v1/job-descriptions/analyze", json={"text": sample_jd_text})
    assert jd_resp.status_code == 200
    assert "FastAPI" in jd_resp.json()["required_skills"]

    match_resp = client.post(
        "/api/v1/match",
        json={
            "resume_text": strong_resume_text,
            "resume_filename": "strong.txt",
            "job_description_text": sample_jd_text,
            "use_workflow": True,
        },
    )
    assert match_resp.status_code == 200
    match_data = match_resp.json()
    assert match_data["human_review_required"] is True

    exp_md = client.post(
        "/api/v1/reports/export",
        json={"match_result": match_data, "format": "markdown"},
    )
    assert exp_md.status_code == 200
    assert b"Resume Match Report" in exp_md.content

    exp_pdf = client.post(
        "/api/v1/reports/export",
        json={"match_result": match_data, "format": "pdf"},
    )
    assert exp_pdf.status_code == 200
    assert exp_pdf.content.startswith(b"%PDF")


def test_rag_endpoints_session_isolated(strong_resume_text: str):
    idx_resp = client.post(
        "/api/v1/rag/index",
        json={
            "session_id": "api_sess_1",
            "resume_text": strong_resume_text,
            "filename": "strong.txt",
        },
    )
    assert idx_resp.status_code == 200
    assert idx_resp.json()["chunks_indexed"] >= 1

    ask_ok = client.post(
        "/api/v1/rag/ask",
        json={
            "session_id": "api_sess_1",
            "question": "What evidence supports Python and FAISS experience?",
        },
    )
    assert ask_ok.status_code == 200
    assert len(ask_ok.json()["citations"]) >= 1

    ask_empty = client.post(
        "/api/v1/rag/ask",
        json={
            "session_id": "api_sess_other",
            "question": "What evidence supports Python?",
        },
    )
    assert ask_empty.status_code == 200
    assert ask_empty.json()["missing_information_detected"] is True

    clr = client.delete("/api/v1/rag/session/api_sess_1")
    assert clr.status_code == 200
