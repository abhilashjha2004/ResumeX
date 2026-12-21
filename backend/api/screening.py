"""Resume upload and NLP screening endpoints."""

import json
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from backend.api.serializers import serialize_job, serialize_result_summary
from backend.database import get_db
from backend.models import Candidate, JobDescription, ScreeningResult
from backend.resume_parser import (
    ResumeParsingError,
    extract_candidate_info,
    extract_resume_text,
)
from backend.schemas import ScreenResumesResponse
from backend.screening import screen_resume

router = APIRouter(prefix="/api", tags=["Screening"])

MAX_FILES_PER_BATCH = 20


@router.post(
    "/screen-resumes",
    response_model=ScreenResumesResponse,
    status_code=status.HTTP_201_CREATED,
)
async def screen_resumes(
    job_title: str = Form(..., description="Target job title"),
    job_description: str = Form(..., description="Target job description text"),
    files: List[UploadFile] = File(..., description="One or more PDF/DOCX resumes"),
    db: Session = Depends(get_db),
) -> ScreenResumesResponse:
    """Upload one or more PDF/DOCX resumes, screen them against a job description, and store results."""
    cleaned_title = job_title.strip()
    cleaned_description = job_description.strip()

    if len(cleaned_title) < 2 or len(cleaned_title) > 255:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job title must be between 2 and 255 characters.",
        )

    if len(cleaned_description) < 10:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Job description must be at least 10 characters long.",
        )

    if not files:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please upload at least one PDF or DOCX resume.",
        )

    if len(files) > MAX_FILES_PER_BATCH:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"You can upload at most {MAX_FILES_PER_BATCH} resumes per screening batch.",
        )

    # Validate and parse all resumes before committing anything to the database
    parsed_resumes = []
    for upload in files:
        filename = upload.filename or ""
        file_bytes = await upload.read()

        try:
            extracted_text = extract_resume_text(filename, file_bytes)
        except ResumeParsingError as exc:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=str(exc),
            ) from exc

        candidate_info = extract_candidate_info(extracted_text, filename)
        screening_output = screen_resume(cleaned_description, extracted_text)

        parsed_resumes.append(
            {
                "filename": filename,
                "extracted_text": extracted_text,
                "candidate_info": candidate_info,
                "screening": screening_output,
            }
        )

    job = JobDescription(
        job_title=cleaned_title,
        job_description=cleaned_description,
    )
    db.add(job)
    db.flush()

    created_results: List[ScreeningResult] = []
    for item in parsed_resumes:
        info = item["candidate_info"]
        candidate = Candidate(
            name=info["name"],
            email=info["email"],
            phone=info["phone"],
            resume_filename=item["filename"],
            extracted_text=item["extracted_text"],
        )
        db.add(candidate)
        db.flush()

        sc = item["screening"]
        result = ScreeningResult(
            candidate_id=candidate.id,
            job_id=job.id,
            matching_score=sc["matching_score"],
            matching_skills=json.dumps(sc["matching_skills"]),
            missing_skills=json.dumps(sc["missing_skills"]),
            recommendation=sc["recommendation"],
        )
        db.add(result)
        db.flush()
        created_results.append(result)

    db.commit()
    db.refresh(job)
    for result in created_results:
        db.refresh(result)

    # Return candidates ranked highest-to-lowest matching score
    created_results.sort(key=lambda r: r.matching_score, reverse=True)
    summaries = [serialize_result_summary(r) for r in created_results]

    return ScreenResumesResponse(
        message=f"Successfully screened {len(summaries)} resume(s) for '{job.job_title}'.",
        job=serialize_job(job),
        total_screened=len(summaries),
        results=summaries,
    )
