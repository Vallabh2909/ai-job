"""
Pydantic schemas for request/response validation.
"""
from pydantic import BaseModel
from typing import Optional, List
from datetime import datetime


# ── Job Schemas ────────────────────────────────────────────────────────────────

class JobBase(BaseModel):
    title: str
    company: Optional[str] = None
    location: Optional[str] = None
    job_url: Optional[str] = None
    posted: Optional[str] = None
    description: Optional[str] = None
    seniority_level: Optional[str] = None
    employment_type: Optional[str] = None
    job_function: Optional[str] = None
    industries: Optional[str] = None
    match_score: Optional[float] = None
    match_reason: Optional[str] = None
    key_requirements: Optional[str] = None
    matching_skills: Optional[str] = None


class JobCreate(JobBase):
    search_session_id: int


class JobUpdate(BaseModel):
    is_bookmarked: Optional[bool] = None
    is_applied: Optional[bool] = None
    notes: Optional[str] = None


class JobResponse(JobBase):
    id: int
    search_session_id: int
    is_bookmarked: bool
    is_applied: bool
    notes: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ── Search Session Schemas ─────────────────────────────────────────────────────

class SearchSessionCreate(BaseModel):
    search_keywords: str
    search_location: str = "Pune"
    pages: int = 2


class SearchSessionResponse(BaseModel):
    id: int
    candidate_summary: Optional[str] = None
    search_keywords: str
    search_location: str
    status: str
    created_at: datetime
    updated_at: datetime
    job_count: Optional[int] = 0

    class Config:
        from_attributes = True


class SearchSessionDetail(SearchSessionResponse):
    jobs: List[JobResponse] = []

    class Config:
        from_attributes = True


# ── Import Schemas ─────────────────────────────────────────────────────────────

class ImportJobsRequest(BaseModel):
    """For importing jobs from jobs.json format."""
    candidate_summary: Optional[str] = None
    search_keywords: str
    search_location: str
    matched_jobs: List[dict]
