"""End-to-end tests for ResumeX backend API, NLP screening, and static frontend serving."""

import io
from pathlib import Path

import pytest
from docx import Document
from fastapi.testclient import TestClient
from reportlab.pdfgen import canvas
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from api.index import app as vercel_app
from backend.database import Base, get_db
from backend.main import app
from backend.screening import screen_resume


def make_pdf_bytes(lines: list[str]) -> bytes:
    """Create a real multi-line PDF document in memory using reportlab."""
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    y = 780
    for line in lines:
        pdf.drawString(50, y, line)
        y -= 18
    pdf.save()
    buffer.seek(0)
    return buffer.read()


def make_docx_bytes(lines: list[str]) -> bytes:
    """Create a real DOCX document in memory using python-docx."""
    doc = Document()
    for line in lines:
        doc.add_paragraph(line)
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.read()


@pytest.fixture()
def client(tmp_path: Path):
    """Provide a TestClient backed by an isolated temporary SQLite database."""
    db_file = tmp_path / "test_resumex.db"
    test_engine = create_engine(
        f"sqlite:///{db_file.as_posix()}",
        connect_args={"check_same_thread": False},
    )
    TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    def override_get_db():
        db = TestingSessionLocal()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
    test_engine.dispose()


def test_vercel_entrypoint_exports_fastapi_app():
    assert vercel_app is app


def test_health_and_frontend_routes(client: TestClient):
    health = client.get("/api/health")
    assert health.status_code == 200
    payload = health.json()
    assert payload["status"] == "ok"
    assert payload["database_connected"] is True

    for path in ["/", "/index.html", "/screening.html", "/results.html", "/candidate.html", "/css/style.css", "/js/app.js"]:
        resp = client.get(path)
        assert resp.status_code == 200, f"Expected 200 for {path}, got {resp.status_code}"


def test_skill_matching_example():
    jd = "Python, SQL, FastAPI, Machine Learning, Pandas."
    resume = "Python, SQL, Pandas, HTML, CSS."
    output = screen_resume(jd, resume)

    assert output["matching_skills"] == ["Python", "SQL", "Pandas"]
    assert output["missing_skills"] == ["FastAPI", "Machine Learning"]
    assert 0.0 < output["matching_score"] < 100.0
    assert output["recommendation"] in {"Strong Match", "Moderate Match", "Low Match"}


def test_jobs_endpoints(client: TestClient):
    create_resp = client.post(
        "/api/jobs",
        json={
            "job_title": "Backend Engineer",
            "job_description": "Build REST API services using Python, FastAPI, PostgreSQL, and Docker.",
        },
    )
    assert create_resp.status_code == 201
    job = create_resp.json()
    assert job["job_title"] == "Backend Engineer"
    assert "Python" in job["required_skills"]
    assert "FastAPI" in job["required_skills"]

    list_resp = client.get("/api/jobs")
    assert list_resp.status_code == 200
    jobs = list_resp.json()
    assert len(jobs) == 1
    assert jobs[0]["id"] == job["id"]


def test_full_screening_workflow_and_crud(client: TestClient):
    strong_pdf = make_pdf_bytes(
        [
            "Aarav Sharma",
            "aarav.sharma@example.com | +1-555-234-5678",
            "Summary: Python Backend Developer specializing in FastAPI, SQL, PostgreSQL, Pandas, Machine Learning, Docker, and Git.",
            "Skills: Python, FastAPI, SQL, PostgreSQL, Pandas, Scikit-learn, Machine Learning, Docker, Git, REST API.",
        ]
    )
    moderate_docx = make_docx_bytes(
        [
            "Maya Patel",
            "maya.patel@example.com",
            "Phone: (415) 890-1234",
            "Summary: Frontend and Web Developer with HTML, CSS, JavaScript, React, Python, and SQL.",
        ]
    )

    files = [
        ("files", ("aarav_sharma_resume.pdf", strong_pdf, "application/pdf")),
        (
            "files",
            (
                "maya_patel_resume.docx",
                moderate_docx,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            ),
        ),
    ]

    resp = client.post(
        "/api/screen-resumes",
        data={
            "job_title": "Python ML Backend Developer",
            "job_description": "Python, FastAPI, SQL, PostgreSQL, Pandas, Scikit-learn, Machine Learning, Docker, Git",
        },
        files=files,
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    assert data["total_screened"] == 2
    results = data["results"]
    # Results must be ranked highest score first
    assert results[0]["matching_score"] >= results[1]["matching_score"]
    assert results[0]["candidate_name"] == "Aarav Sharma"
    assert results[0]["email"] == "aarav.sharma@example.com"
    assert "555-234-5678" in results[0]["phone"]
    assert results[1]["candidate_name"] == "Maya Patel"

    # Dashboard metrics reflect screened candidates
    dash_resp = client.get("/api/dashboard")
    assert dash_resp.status_code == 200
    dash = dash_resp.json()
    assert dash["stats"]["total_resumes_screened"] == 2
    assert dash["stats"]["total_candidates"] == 2
    assert dash["stats"]["average_matching_score"] > 0

    # Results sorting & search
    asc_resp = client.get("/api/results?sort_by=score_asc")
    assert asc_resp.status_code == 200
    asc_results = asc_resp.json()
    assert asc_results[0]["matching_score"] <= asc_results[1]["matching_score"]

    search_resp = client.get("/api/results?search=Maya")
    assert search_resp.status_code == 200
    assert len(search_resp.json()) == 1
    assert search_resp.json()[0]["candidate_name"] == "Maya Patel"

    # Candidate detail endpoint
    detail_id = results[0]["id"]
    detail_resp = client.get(f"/api/results/{detail_id}")
    assert detail_resp.status_code == 200
    detail = detail_resp.json()
    assert "FastAPI" in detail["matching_skills"]
    assert "Aarav Sharma" in detail["extracted_text"]

    # Delete endpoint
    del_resp = client.delete(f"/api/results/{detail_id}")
    assert del_resp.status_code == 200
    assert client.get(f"/api/results/{detail_id}").status_code == 404


def test_invalid_files_are_rejected(client: TestClient):
    # Unsupported .txt extension
    resp_txt = client.post(
        "/api/screen-resumes",
        data={"job_title": "Python Dev", "job_description": "Need Python, SQL, FastAPI experience."},
        files=[("files", ("notes.txt", b"Python SQL FastAPI", "text/plain"))],
    )
    assert resp_txt.status_code == 400
    assert "Only PDF (.pdf) and DOCX (.docx)" in resp_txt.json()["detail"]

    # Empty PDF file
    resp_empty = client.post(
        "/api/screen-resumes",
        data={"job_title": "Python Dev", "job_description": "Need Python, SQL, FastAPI experience."},
        files=[("files", ("empty.pdf", b"", "application/pdf"))],
    )
    assert resp_empty.status_code == 400
    assert "empty" in resp_empty.json()["detail"].lower()

    # Corrupted PDF bytes
    resp_corrupt = client.post(
        "/api/screen-resumes",
        data={"job_title": "Python Dev", "job_description": "Need Python, SQL, FastAPI experience."},
        files=[("files", ("broken.pdf", b"not-a-real-pdf-header", "application/pdf"))],
    )
    assert resp_corrupt.status_code == 400

    # Oversized file (> 4 MB)
    oversized = b"%PDF-1.4\n" + (b"A" * (4 * 1024 * 1024 + 100))
    resp_large = client.post(
        "/api/screen-resumes",
        data={"job_title": "Python Dev", "job_description": "Need Python, SQL, FastAPI experience."},
        files=[("files", ("huge.pdf", oversized, "application/pdf"))],
    )
    assert resp_large.status_code == 400
    assert "size limit" in resp_large.json()["detail"].lower()
