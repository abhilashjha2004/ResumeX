"""Job description endpoints for ResumeX."""

from typing import List
from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from backend.api.serializers import serialize_job
from backend.database import get_db
from backend.models import JobDescription
from backend.schemas import JobCreate, JobOut

router = APIRouter(prefix="/api", tags=["Jobs"])


@router.post("/jobs", response_model=JobOut, status_code=status.HTTP_201_CREATED)
def create_job(payload: JobCreate, db: Session = Depends(get_db)) -> JobOut:
    """Create and persist a new job description."""
    job = JobDescription(
        job_title=payload.job_title,
        job_description=payload.job_description,
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return serialize_job(job)


@router.get("/jobs", response_model=List[JobOut])
def list_jobs(db: Session = Depends(get_db)) -> List[JobOut]:
    """List all saved job descriptions ordered by most recent first."""
    jobs = (
        db.query(JobDescription)
        .order_by(JobDescription.created_at.desc(), JobDescription.id.desc())
        .all()
    )
    return [serialize_job(job) for job in jobs]
