"""SQLAlchemy ORM models for ResumeX."""

from datetime import datetime, timezone
from sqlalchemy import Column, DateTime, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from backend.database import Base


class Candidate(Base):
    """Stores parsed candidate information and extracted resume text."""

    __tablename__ = "candidates"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(255), nullable=False)
    email = Column(String(255), nullable=False, default="Not provided")
    phone = Column(String(100), nullable=False, default="Not provided")
    resume_filename = Column(String(255), nullable=False)
    extracted_text = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    screening_results = relationship(
        "ScreeningResult",
        back_populates="candidate",
        cascade="all, delete-orphan",
    )


class JobDescription(Base):
    """Stores job titles and descriptions submitted for resume screening."""

    __tablename__ = "job_descriptions"

    id = Column(Integer, primary_key=True, index=True)
    job_title = Column(String(255), nullable=False)
    job_description = Column(Text, nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    screening_results = relationship(
        "ScreeningResult",
        back_populates="job",
        cascade="all, delete-orphan",
    )


class ScreeningResult(Base):
    """Stores NLP matching scores, skill comparisons, and recommendations."""

    __tablename__ = "screening_results"

    id = Column(Integer, primary_key=True, index=True)
    candidate_id = Column(
        Integer,
        ForeignKey("candidates.id", ondelete="CASCADE"),
        nullable=False,
    )
    job_id = Column(
        Integer,
        ForeignKey("job_descriptions.id", ondelete="CASCADE"),
        nullable=False,
    )
    matching_score = Column(Float, nullable=False)
    matching_skills = Column(Text, nullable=False, default="[]")
    missing_skills = Column(Text, nullable=False, default="[]")
    recommendation = Column(String(100), nullable=False)
    created_at = Column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    candidate = relationship("Candidate", back_populates="screening_results")
    job = relationship("JobDescription", back_populates="screening_results")
