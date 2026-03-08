"""
SQLAlchemy ORM models for the job finder app.
"""
from sqlalchemy import (
    Column, Integer, String, Text, Float, DateTime, ForeignKey, Boolean
)
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from database import Base


class SearchSession(Base):
    """A single job search run — stores the search parameters and candidate info."""
    __tablename__ = "search_sessions"

    id = Column(Integer, primary_key=True, index=True)
    candidate_summary = Column(Text, nullable=True)
    search_keywords = Column(String(500), nullable=False)
    search_location = Column(String(255), nullable=False)
    status = Column(
        String(50), default="pending"
    )  # pending | running | completed | failed
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    # Relationship
    jobs = relationship(
        "Job", back_populates="search_session", cascade="all, delete-orphan"
    )


class Job(Base):
    """A single scraped job listing with match score."""
    __tablename__ = "jobs"

    id = Column(Integer, primary_key=True, index=True)
    search_session_id = Column(
        Integer, ForeignKey("search_sessions.id"), nullable=False
    )

    # Core fields from scraping
    title = Column(String(500), nullable=False)
    company = Column(String(500), nullable=True)
    location = Column(String(500), nullable=True)
    job_url = Column(Text, nullable=True)
    posted = Column(String(100), nullable=True)
    description = Column(Text, nullable=True)

    # Job criteria
    seniority_level = Column(String(100), nullable=True)
    employment_type = Column(String(100), nullable=True)
    job_function = Column(String(255), nullable=True)
    industries = Column(String(255), nullable=True)

    # Matching
    match_score = Column(Float, nullable=True)
    match_reason = Column(Text, nullable=True)
    key_requirements = Column(Text, nullable=True)  # JSON array as text
    matching_skills = Column(Text, nullable=True)    # JSON array as text

    # User actions
    is_bookmarked = Column(Boolean, default=False)
    is_applied = Column(Boolean, default=False)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    # Relationship
    search_session = relationship("SearchSession", back_populates="jobs")
