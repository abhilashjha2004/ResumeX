"""Shared serialization helpers converting ORM models into Pydantic schemas."""

import json
from typing import List

from backend.models import JobDescription, ScreeningResult
from backend.schemas import JobOut, ScreeningResultDetail, ScreeningResultSummary
from backend.screening import extract_skills


def parse_skill_list(raw_json: str) -> List[str]:
    """Safely deserialize a JSON-encoded list of skills."""
    if not raw_json:
        return []
    try:
        parsed = json.loads(raw_json)
        return [str(item) for item in parsed] if isinstance(parsed, list) else []
    except (json.JSONDecodeError, TypeError):
        return []


def serialize_job(job: JobDescription) -> JobOut:
    """Convert a JobDescription ORM object into a JobOut schema."""
    return JobOut(
        id=job.id,
        job_title=job.job_title,
        job_description=job.job_description,
        required_skills=extract_skills(job.job_description),
        created_at=job.created_at,
    )


def serialize_result_summary(result: ScreeningResult) -> ScreeningResultSummary:
    """Convert a ScreeningResult ORM object into a summary schema."""
    return ScreeningResultSummary(
        id=result.id,
        candidate_id=result.candidate_id,
        job_id=result.job_id,
        candidate_name=result.candidate.name,
        email=result.candidate.email,
        phone=result.candidate.phone,
        resume_filename=result.candidate.resume_filename,
        job_title=result.job.job_title,
        matching_score=result.matching_score,
        matching_skills=parse_skill_list(result.matching_skills),
        missing_skills=parse_skill_list(result.missing_skills),
        recommendation=result.recommendation,
        created_at=result.created_at,
    )


def serialize_result_detail(result: ScreeningResult) -> ScreeningResultDetail:
    """Convert a ScreeningResult ORM object into a detailed view schema."""
    resume_skills = extract_skills(result.candidate.extracted_text)
    required_skills = extract_skills(result.job.job_description)

    return ScreeningResultDetail(
        id=result.id,
        candidate_id=result.candidate_id,
        job_id=result.job_id,
        candidate_name=result.candidate.name,
        email=result.candidate.email,
        phone=result.candidate.phone,
        resume_filename=result.candidate.resume_filename,
        job_title=result.job.job_title,
        job_description=result.job.job_description,
        extracted_text=result.candidate.extracted_text,
        matching_score=result.matching_score,
        matching_skills=parse_skill_list(result.matching_skills),
        missing_skills=parse_skill_list(result.missing_skills),
        resume_skills=resume_skills,
        required_skills=required_skills,
        recommendation=result.recommendation,
        created_at=result.created_at,
    )
