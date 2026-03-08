"""
FastAPI backend for AI Job Finder.
Runs the job_finder.py AI agent to scrape, match, and score jobs,
then stores everything in the database for the React frontend.
"""
import json
import glob
import os
import subprocess
import sys
import threading
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, Depends, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session
from sqlalchemy import func as sa_func

from database import engine, get_db, Base
from models import SearchSession, Job
from schemas import (
    SearchSessionCreate,
    SearchSessionResponse,
    SearchSessionDetail,
    JobResponse,
    JobUpdate,
    ImportJobsRequest,
)

# Path to the job_finder agent and results dir (one level up from backend/)
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
JOB_FINDER_SCRIPT = os.path.join(PROJECT_ROOT, "job_finder.py")
RESULTS_DIR = os.path.join(PROJECT_ROOT, "results")


# ── Lifespan ───────────────────────────────────────────────────────────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    # Create tables on startup
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title="AI Job Finder API",
    description="Backend API for the AI-powered job search dashboard",
    version="1.0.0",
    lifespan=lifespan,
)

# ── CORS ───────────────────────────────────────────────────────────────────────
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ══════════════════════════════════════════════════════════════════════════════
#  SEARCH SESSIONS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/sessions", response_model=list[SearchSessionResponse])
def list_sessions(db: Session = Depends(get_db)):
    """List all search sessions with job count."""
    sessions = db.query(SearchSession).order_by(SearchSession.created_at.desc()).all()
    result = []
    for s in sessions:
        job_count = db.query(sa_func.count(Job.id)).filter(
            Job.search_session_id == s.id
        ).scalar()
        data = SearchSessionResponse.model_validate(s)
        data.job_count = job_count
        result.append(data)
    return result


@app.get("/api/sessions/{session_id}", response_model=SearchSessionDetail)
def get_session(session_id: int, db: Session = Depends(get_db)):
    """Get a session with all its jobs."""
    session = db.query(SearchSession).filter(SearchSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")

    # Eager load jobs sorted by match_score desc
    jobs = (
        db.query(Job)
        .filter(Job.search_session_id == session_id)
        .order_by(Job.match_score.desc().nullslast())
        .all()
    )

    data = SearchSessionDetail.model_validate(session)
    data.jobs = [JobResponse.model_validate(j) for j in jobs]
    data.job_count = len(jobs)
    return data


@app.delete("/api/sessions/{session_id}")
def delete_session(session_id: int, db: Session = Depends(get_db)):
    """Delete a session and all its jobs."""
    session = db.query(SearchSession).filter(SearchSession.id == session_id).first()
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    db.delete(session)
    db.commit()
    return {"message": "Session deleted"}


# ══════════════════════════════════════════════════════════════════════════════
#  SEARCH — runs the actual job_finder.py AI agent
# ══════════════════════════════════════════════════════════════════════════════

def _import_results_to_db(session_id: int, results: dict):
    """Take the JSON output from job_finder agent and insert into DB."""
    from database import SessionLocal

    db = SessionLocal()
    try:
        session = db.query(SearchSession).filter(SearchSession.id == session_id).first()
        if not session:
            return

        # Update session with candidate info from agent
        session.candidate_summary = results.get("candidate_summary", "")
        session.search_keywords = results.get("search_keywords", session.search_keywords)
        session.search_location = results.get("search_location", session.search_location)

        matched_jobs = results.get("matched_jobs", [])
        for j in matched_jobs:
            job = Job(
                search_session_id=session_id,
                title=j.get("title", "Unknown"),
                company=j.get("company"),
                location=j.get("location"),
                job_url=j.get("job_url"),
                posted=j.get("posted"),
                description=j.get("description"),
                match_score=j.get("match_score"),
                match_reason=j.get("match_reason"),
                key_requirements=json.dumps(j["key_requirements"])
                if j.get("key_requirements")
                else None,
                matching_skills=json.dumps(j["matching_skills"])
                if j.get("matching_skills")
                else None,
            )
            db.add(job)

        session.status = "completed"
        db.commit()
        print(f"✅ Imported {len(matched_jobs)} AI-matched jobs into DB for session {session_id}")
    except Exception as e:
        session = db.query(SearchSession).filter(SearchSession.id == session_id).first()
        if session:
            session.status = "failed"
            db.commit()
        print(f"❌ DB import error: {e}")
    finally:
        db.close()


def _run_agent(session_id: int, keywords: str, location: str, pages: int):
    """
    Background task: run the job_finder.py AI agent as a subprocess.
    The agent scrapes LinkedIn, parses the resume, matches jobs using AI,
    scores them, and saves results to results/jobs_<timestamp>.json.
    We then read that JSON and import everything into the database.
    """
    from database import SessionLocal

    db = SessionLocal()
    try:
        session = db.query(SearchSession).filter(SearchSession.id == session_id).first()
        if not session:
            return
        session.status = "running"
        db.commit()
        db.close()

        # Snapshot existing result files so we can detect the new one
        existing_files = set(glob.glob(os.path.join(RESULTS_DIR, "jobs_*.json")))

        # Build the command to run job_finder.py
        # Use the project-level .venv if it exists, otherwise system python
        project_venv_python = os.path.join(PROJECT_ROOT, ".venv", "bin", "python")
        if os.path.exists(project_venv_python):
            python_exe = project_venv_python
        else:
            python_exe = sys.executable

        cmd = [
            python_exe,
            JOB_FINDER_SCRIPT,
            "--keywords", keywords,
            "--location", location,
            "--pages", str(pages),
        ]

        print(f"🚀 Running AI agent: {' '.join(cmd)}")

        # Run the agent subprocess (this can take a few minutes)
        result = subprocess.run(
            cmd,
            cwd=PROJECT_ROOT,
            capture_output=True,
            text=True,
            timeout=600,  # 10 minute timeout
        )

        print(f"Agent stdout (last 500 chars): ...{result.stdout[-500:]}")
        if result.returncode != 0:
            print(f"Agent stderr: {result.stderr[-500:]}")

        # Find the new result file created by the agent
        current_files = set(glob.glob(os.path.join(RESULTS_DIR, "jobs_*.json")))
        new_files = current_files - existing_files

        if new_files:
            # Use the newest file
            result_file = max(new_files, key=os.path.getmtime)
            print(f"📄 Found agent output: {result_file}")

            with open(result_file, "r", encoding="utf-8") as f:
                results_data = json.load(f)

            _import_results_to_db(session_id, results_data)
        else:
            # Agent may have failed — check if there's any result file at all
            print("⚠️ No new result file found from agent.")
            db2 = SessionLocal()
            session = db2.query(SearchSession).filter(SearchSession.id == session_id).first()
            if session:
                session.status = "failed"
                db2.commit()
            db2.close()

    except subprocess.TimeoutExpired:
        print(f"⏰ Agent timed out for session {session_id}")
        db2 = SessionLocal()
        session = db2.query(SearchSession).filter(SearchSession.id == session_id).first()
        if session:
            session.status = "failed"
            db2.commit()
        db2.close()
    except Exception as e:
        print(f"❌ Agent error: {e}")
        db2 = SessionLocal()
        session = db2.query(SearchSession).filter(SearchSession.id == session_id).first()
        if session:
            session.status = "failed"
            db2.commit()
        db2.close()


@app.post("/api/search", response_model=SearchSessionResponse)
def start_search(req: SearchSessionCreate, db: Session = Depends(get_db)):
    """Start a new job search — runs the AI agent in the background.
    
    The agent will:
    1. Parse your resume to understand skills & experience
    2. Scrape LinkedIn for matching jobs
    3. Fetch detailed descriptions for top candidates
    4. Score & rank each job using AI (0-100 match score)
    5. Save everything to the database
    """
    session = SearchSession(
        search_keywords=req.search_keywords,
        search_location=req.search_location,
        status="pending",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    # Run the AI agent in a background thread
    thread = threading.Thread(
        target=_run_agent,
        args=(session.id, req.search_keywords, req.search_location, req.pages),
        daemon=True,
    )
    thread.start()

    data = SearchSessionResponse.model_validate(session)
    data.job_count = 0
    return data


# ══════════════════════════════════════════════════════════════════════════════
#  JOBS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/jobs", response_model=list[JobResponse])
def list_jobs(
    session_id: Optional[int] = Query(None),
    bookmarked: Optional[bool] = Query(None),
    applied: Optional[bool] = Query(None),
    search: Optional[str] = Query(None),
    db: Session = Depends(get_db),
):
    """List jobs with optional filters."""
    q = db.query(Job)
    if session_id is not None:
        q = q.filter(Job.search_session_id == session_id)
    if bookmarked is not None:
        q = q.filter(Job.is_bookmarked == bookmarked)
    if applied is not None:
        q = q.filter(Job.is_applied == applied)
    if search:
        q = q.filter(
            Job.title.ilike(f"%{search}%")
            | Job.company.ilike(f"%{search}%")
            | Job.location.ilike(f"%{search}%")
        )
    return q.order_by(Job.match_score.desc().nullslast(), Job.created_at.desc()).all()


@app.get("/api/jobs/{job_id}", response_model=JobResponse)
def get_job(job_id: int, db: Session = Depends(get_db)):
    """Get a single job by ID."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return job


@app.patch("/api/jobs/{job_id}", response_model=JobResponse)
def update_job(job_id: int, update: JobUpdate, db: Session = Depends(get_db)):
    """Update job fields (bookmark, applied, notes)."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")

    update_data = update.model_dump(exclude_unset=True)
    for key, val in update_data.items():
        setattr(job, key, val)
    db.commit()
    db.refresh(job)
    return job


@app.delete("/api/jobs/{job_id}")
def delete_job(job_id: int, db: Session = Depends(get_db)):
    """Delete a job."""
    job = db.query(Job).filter(Job.id == job_id).first()
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    db.delete(job)
    db.commit()
    return {"message": "Job deleted"}


# ══════════════════════════════════════════════════════════════════════════════
#  IMPORT — import from the existing jobs.json format
# ══════════════════════════════════════════════════════════════════════════════

@app.post("/api/import", response_model=SearchSessionResponse)
def import_jobs(req: ImportJobsRequest, db: Session = Depends(get_db)):
    """Import jobs from the old JSON format into the database."""
    session = SearchSession(
        candidate_summary=req.candidate_summary,
        search_keywords=req.search_keywords,
        search_location=req.search_location,
        status="completed",
    )
    db.add(session)
    db.commit()
    db.refresh(session)

    for j in req.matched_jobs:
        job = Job(
            search_session_id=session.id,
            title=j.get("title", "Unknown"),
            company=j.get("company"),
            location=j.get("location"),
            job_url=j.get("job_url"),
            posted=j.get("posted"),
            description=j.get("description"),
            match_score=j.get("match_score"),
            match_reason=j.get("match_reason"),
            key_requirements=json.dumps(j["key_requirements"])
            if j.get("key_requirements")
            else None,
            matching_skills=json.dumps(j["matching_skills"])
            if j.get("matching_skills")
            else None,
        )
        db.add(job)

    db.commit()

    data = SearchSessionResponse.model_validate(session)
    data.job_count = len(req.matched_jobs)
    return data


# ══════════════════════════════════════════════════════════════════════════════
#  STATS
# ══════════════════════════════════════════════════════════════════════════════

@app.get("/api/stats")
def get_stats(db: Session = Depends(get_db)):
    """Dashboard statistics."""
    total_jobs = db.query(sa_func.count(Job.id)).scalar()
    total_sessions = db.query(sa_func.count(SearchSession.id)).scalar()
    bookmarked = db.query(sa_func.count(Job.id)).filter(Job.is_bookmarked == True).scalar()
    applied = db.query(sa_func.count(Job.id)).filter(Job.is_applied == True).scalar()
    avg_score = db.query(sa_func.avg(Job.match_score)).filter(Job.match_score.isnot(None)).scalar()

    return {
        "total_jobs": total_jobs,
        "total_sessions": total_sessions,
        "bookmarked": bookmarked,
        "applied": applied,
        "avg_match_score": round(avg_score, 1) if avg_score else 0,
    }


# ── Health ─────────────────────────────────────────────────────────────────────

@app.get("/api/health")
def health():
    return {"status": "ok"}
