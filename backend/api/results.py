"""Screening results, candidate detail, and dashboard endpoints."""

from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from backend.api.serializers import (
    serialize_result_detail,
    serialize_result_summary,
)
from backend.database import get_db
from backend.models import Candidate, ScreeningResult
from backend.schemas import (
    DashboardResponse,
    DashboardStats,
    DeleteResponse,
    ScreeningResultDetail,
    ScreeningResultSummary,
)

router = APIRouter(prefix="/api", tags=["Results & Dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db)) -> DashboardResponse:
    """Return aggregate recruitment metrics, recent activity, and top-scoring candidates."""
    total_resumes_screened = db.query(func.count(ScreeningResult.id)).scalar() or 0
    total_candidates = db.query(func.count(Candidate.id)).scalar() or 0
    avg_score_raw = db.query(func.avg(ScreeningResult.matching_score)).scalar()
    average_matching_score = round(float(avg_score_raw), 2) if avg_score_raw is not None else 0.0
    shortlisted_candidates = (
        db.query(func.count(ScreeningResult.id))
        .filter(ScreeningResult.matching_score >= 75.0)
        .scalar()
        or 0
    )

    recent_rows = (
        db.query(ScreeningResult)
        .options(
            joinedload(ScreeningResult.candidate),
            joinedload(ScreeningResult.job),
        )
        .order_by(ScreeningResult.created_at.desc(), ScreeningResult.id.desc())
        .limit(6)
        .all()
    )

    top_rows = (
        db.query(ScreeningResult)
        .options(
            joinedload(ScreeningResult.candidate),
            joinedload(ScreeningResult.job),
        )
        .order_by(ScreeningResult.matching_score.desc(), ScreeningResult.id.desc())
        .limit(5)
        .all()
    )

    return DashboardResponse(
        stats=DashboardStats(
            total_resumes_screened=total_resumes_screened,
            total_candidates=total_candidates,
            average_matching_score=average_matching_score,
            shortlisted_candidates=shortlisted_candidates,
        ),
        recent_activity=[serialize_result_summary(r) for r in recent_rows],
        top_candidates=[serialize_result_summary(r) for r in top_rows],
    )


@router.get("/results", response_model=List[ScreeningResultSummary])
def list_results(
    job_id: Optional[int] = Query(default=None, description="Filter by job ID"),
    recommendation: Optional[str] = Query(
        default=None, description="Filter by recommendation category"
    ),
    search: Optional[str] = Query(
        default=None, description="Search candidate name, email, or job title"
    ),
    sort_by: str = Query(
        default="score_desc",
        pattern="^(score_desc|score_asc|date_desc|date_asc)$",
        description="Sort order for screening results",
    ),
    db: Session = Depends(get_db),
) -> List[ScreeningResultSummary]:
    """List screening results with optional filtering and sorting."""
    query = db.query(ScreeningResult).options(
        joinedload(ScreeningResult.candidate),
        joinedload(ScreeningResult.job),
    )

    if job_id is not None:
        query = query.filter(ScreeningResult.job_id == job_id)

    if recommendation and recommendation.strip():
        query = query.filter(ScreeningResult.recommendation == recommendation.strip())

    rows = query.all()

    if search and search.strip():
        term = search.strip().lower()
        rows = [
            row
            for row in rows
            if term in row.candidate.name.lower()
            or term in row.candidate.email.lower()
            or term in row.job.job_title.lower()
        ]

    if sort_by == "score_desc":
        rows.sort(key=lambda r: (r.matching_score, r.id), reverse=True)
    elif sort_by == "score_asc":
        rows.sort(key=lambda r: (r.matching_score, r.id))
    elif sort_by == "date_asc":
        rows.sort(key=lambda r: (r.created_at, r.id))
    else:  # date_desc
        rows.sort(key=lambda r: (r.created_at, r.id), reverse=True)

    return [serialize_result_summary(r) for r in rows]


@router.get("/results/{result_id}", response_model=ScreeningResultDetail)
def get_result_detail(result_id: int, db: Session = Depends(get_db)) -> ScreeningResultDetail:
    """Retrieve complete details for a single screening result."""
    result = (
        db.query(ScreeningResult)
        .options(
            joinedload(ScreeningResult.candidate),
            joinedload(ScreeningResult.job),
        )
        .filter(ScreeningResult.id == result_id)
        .first()
    )

    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Screening result with ID {result_id} was not found.",
        )

    return serialize_result_detail(result)


@router.delete("/results/{result_id}", response_model=DeleteResponse)
def delete_result(result_id: int, db: Session = Depends(get_db)) -> DeleteResponse:
    """Delete a screening result and clean up its candidate if no longer referenced."""
    result = db.query(ScreeningResult).filter(ScreeningResult.id == result_id).first()
    if not result:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Screening result with ID {result_id} was not found.",
        )

    candidate_id = result.candidate_id
    db.delete(result)
    db.flush()

    remaining_refs = (
        db.query(func.count(ScreeningResult.id))
        .filter(ScreeningResult.candidate_id == candidate_id)
        .scalar()
        or 0
    )
    if remaining_refs == 0:
        candidate = db.query(Candidate).filter(Candidate.id == candidate_id).first()
        if candidate:
            db.delete(candidate)

    db.commit()
    return DeleteResponse(
        message=f"Screening result {result_id} deleted successfully.",
        deleted_id=result_id,
    )
