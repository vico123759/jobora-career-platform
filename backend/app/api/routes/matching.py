"""Matching routes: score jobs against resumes and return recommendations."""

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.models import JobOpportunity, Resume
from app.schemas.schemas import JobMatchRecommendations, JobMatchScore
from app.services.jobs.service import search_cached_jobs
from app.services.matching.service import filter_jobs_for_resume, score_jobs_for_resume

router = APIRouter(tags=["Matching"])


@router.get("/matches/recommendations", response_model=JobMatchRecommendations)
async def recommend_jobs(
    resume_id: int | None = None,
    query: str = "",
    location: str = "",
    work_arrangement: str = "",
    remote_only: bool = False,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Get job recommendations filtered + scored against the user's resume.

    Hard-filters jobs by work_mode_preference and preferred_locations before
    scoring with Gemini. Falls back to unscored jobs if Gemini is unavailable.
    """
    resume = None
    if resume_id is not None:
        resume = (
            db.query(Resume)
            .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found.")

    # Fetch candidate jobs from the cache / live search
    cached = search_cached_jobs(
        db,
        query=query,
        location=location,
        work_arrangement=work_arrangement,
        remote_only=remote_only,
        fresh_only=False,
        limit=max(limit * 3, 50),
    )

    # Hard-filter by resume preferences
    filtered = filter_jobs_for_resume(cached, resume)

    if not filtered:
        return JobMatchRecommendations(
            resume_id=resume_id or 0,
            total_jobs_scored=0,
            matches=[],
        )

    # Score with Gemini
    async with httpx.AsyncClient(timeout=httpx.Timeout(60.0, connect=10.0)) as client:
        scored = await score_jobs_for_resume(client, filtered, resume)

    # Trim to requested limit
    scored = scored[:limit]

    return JobMatchRecommendations(
        resume_id=resume_id or 0,
        total_jobs_scored=len(scored),
        matches=[
            JobMatchScore(**r) for r in scored
        ],
    )


@router.get("/jobs/search-enhanced")
async def search_jobs_enhanced(
    query: str = "",
    location: str = "",
    work_arrangement: str = "",
    remote_only: bool = False,
    resume_id: int | None = None,
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user = Depends(get_current_user),
):
    """Combined search + score endpoint: returns filtered+scored job matches."""
    return await recommend_jobs(
        resume_id=resume_id,
        query=query,
        location=location,
        work_arrangement=work_arrangement,
        remote_only=remote_only,
        limit=limit,
        db=db,
        current_user=current_user,
    )