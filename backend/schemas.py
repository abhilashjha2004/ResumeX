"""Pydantic request and response schemas for ResumeX API."""

from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class JobCreate(BaseModel):
    """Payload for creating a new job description."""

    job_title: str = Field(..., min_length=2, max_length=255)
    job_description: str = Field(..., min_length=10, max_length=25000)

    @field_validator("job_title", "job_description")
    @classmethod
    def strip_and_validate(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Field cannot be empty or whitespace only.")
        return cleaned


class JobOut(BaseModel):
    """Serialized job description returned by the API."""

    id: int
    job_title: str
    job_description: str
    required_skills: List[str] = Field(default_factory=list)
    created_at: datetime


class ScreeningResultSummary(BaseModel):
    """Summary representation of a screening result for tables and lists."""

    id: int
    candidate_id: int
    job_id: int
    candidate_name: str
    email: str
    phone: str
    resume_filename: str
    job_title: str
    matching_score: float
    matching_skills: List[str]
    missing_skills: List[str]
    recommendation: str
    created_at: datetime


class ScreeningResultDetail(ScreeningResultSummary):
    """Detailed screening result including extracted resume text and skill breakdown."""

    job_description: str
    extracted_text: str
    resume_skills: List[str]
    required_skills: List[str]


class ScreenResumesResponse(BaseModel):
    """Response returned after screening one or more resumes."""

    message: str
    job: JobOut
    total_screened: int
    results: List[ScreeningResultSummary]


class DashboardStats(BaseModel):
    """High-level metrics shown on the dashboard."""

    total_resumes_screened: int
    total_candidates: int
    average_matching_score: float
    shortlisted_candidates: int


class DashboardResponse(BaseModel):
    """Payload for GET /api/dashboard."""

    stats: DashboardStats
    recent_activity: List[ScreeningResultSummary]
    top_candidates: List[ScreeningResultSummary]


class HealthResponse(BaseModel):
    """Payload for GET /api/health."""

    status: str
    app_name: str
    database_connected: bool
    database_backend: str
    ephemeral_storage_warning: Optional[str] = None


class DeleteResponse(BaseModel):
    """Payload for DELETE /api/results/{id}."""

    message: str
    deleted_id: int
