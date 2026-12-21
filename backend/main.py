"""Main FastAPI application entry point for ResumeX."""

from contextlib import asynccontextmanager
import os
from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.api import jobs, results, screening
from backend.database import DATABASE_URL, get_db, init_db
from backend.schemas import HealthResponse

PROJECT_ROOT = Path(__file__).resolve().parent.parent
FRONTEND_DIR = PROJECT_ROOT / "frontend"


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize database tables at application startup."""
    init_db()
    yield


app = FastAPI(
    title="ResumeX - AI Resume Screening System",
    description="AI-powered resume screening using TF-IDF vectorization, cosine similarity, and skill matching.",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Register API routers
app.include_router(jobs.router)
app.include_router(screening.router)
app.include_router(results.router)


@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
def health_check(db: Session = Depends(get_db)) -> HealthResponse:
    """Verify API availability and database connectivity."""
    db_connected = False
    try:
        db.execute(text("SELECT 1"))
        db_connected = True
    except Exception:
        db_connected = False

    backend_type = "sqlite" if DATABASE_URL.startswith("sqlite") else "external-sql"
    is_vercel = os.getenv("VERCEL") == "1" or bool(os.getenv("VERCEL_ENV"))
    warning = None
    if is_vercel and backend_type == "sqlite":
        warning = (
            "Running with ephemeral SQLite in /tmp on Vercel. "
            "Set DATABASE_URL to a managed PostgreSQL database for persistent storage."
        )

    return HealthResponse(
        status="ok" if db_connected else "degraded",
        app_name="ResumeX",
        database_connected=db_connected,
        database_backend=backend_type,
        ephemeral_storage_warning=warning,
    )


# Serve static frontend locally and as a fallback
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=str(FRONTEND_DIR), html=True), name="frontend")
