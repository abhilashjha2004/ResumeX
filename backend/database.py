"""Database connection and session management for ResumeX."""

import os
from pathlib import Path
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker

BASE_DIR = Path(__file__).resolve().parent.parent


def get_database_url() -> str:
    """Resolve database URL from environment or choose an appropriate SQLite path.

    On Vercel's serverless filesystem, only /tmp is writable. For persistent
    production storage, configure DATABASE_URL (e.g., PostgreSQL / Neon / Supabase).
    """
    env_url = os.getenv("DATABASE_URL", "").strip()
    if env_url:
        if env_url.startswith("postgres://"):
            return env_url.replace("postgres://", "postgresql://", 1)
        return env_url

    if os.getenv("VERCEL") == "1" or os.getenv("VERCEL_ENV"):
        return "sqlite:////tmp/resumex.db"

    local_db_path = BASE_DIR / "resumex.db"
    return f"sqlite:///{local_db_path.as_posix()}"


DATABASE_URL = get_database_url()
IS_SQLITE = DATABASE_URL.startswith("sqlite")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if IS_SQLITE else {},
    pool_pre_ping=True,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()


def get_db():
    """FastAPI dependency that yields a database session and closes it after use."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db() -> None:
    """Create all database tables if they do not already exist."""
    from backend import models  # noqa: F401

    Base.metadata.create_all(bind=engine)
