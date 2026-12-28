"""Match jobs against a user's resume with hard filtering + Gemini scoring.

Filters jobs by work_mode_preference and preferred_locations BEFORE calling Gemini,
so the model only sees relevant opportunities.
"""

import asyncio
import logging
from typing import Any

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import JobOpportunity, Resume
from app.services.gemini import score_resume_vs_job

logger = logging.getLogger("jobora.matching")

WORK_MODE_MAP = {
    "remote": {"remote"},
    "hybrid": {"hybrid", "remote"},
    "onsite": {"onsite", "hybrid"},
    "both": {"remote", "hybrid", "onsite"},
    "any": {"remote", "hybrid", "onsite"},
}


def _matches_work_mode(job_mode: str | None, user_pref: str | None) -> bool:
    if not user_pref or user_pref == "any":
        return True
    if not job_mode:
        return False
    allowed = WORK_MODE_MAP.get(user_pref.lower(), set())
    return job_mode.lower() in allowed


def _matches_location(job_location: str | None, preferred: list[str] | None) -> bool:
    if not preferred:
        return True
    if not job_location:
        return False
    job_loc_lower = job_location.lower()
    for pref in preferred:
        if not pref:
            continue
        pref_lower = pref.strip().lower()
        if pref_lower in ("remote", "anywhere", "any"):
            return True
        if pref_lower in job_loc_lower:
            return True
    return False


def filter_jobs_for_resume(
    jobs: list[JobOpportunity],
    resume: Resume | None,
) -> list[JobOpportunity]:
    """Hard-filter jobs by resume work_mode_preference and preferred_locations.

    Returns jobs that pass the filter, preserving original order.
    """
    if not resume:
        return jobs
    wm_pref = resume.work_mode_preference
    pref_locs = resume.preferred_locations or []
    filtered: list[JobOpportunity] = []
    for job in jobs:
        if not _matches_work_mode(job.work_arrangement, wm_pref):
            continue
        if not _matches_location(job.location, pref_locs):
            continue
        filtered.append(job)
    return filtered


async def score_jobs_for_resume(
    client,
    jobs: list[JobOpportunity],
    resume: Resume | None,
) -> list[dict]:
    """Score filtered jobs against a resume using Gemini.

    Returns a list of dicts with job dict + score info, sorted by score desc.
    """
    if not resume or not resume.parsed_text:
        return [
            {
                "job": _serialize_job(j),
                "score": 0.0,
                "reason": "No resume available for scoring.",
                "matched_skills": [],
                "missing_skills": [],
            }
            for j in jobs
        ]

    results: list[dict] = []
    for job in jobs:
        result = await score_resume_vs_job(
            client,
            resume.parsed_text or "",
            job.title,
            job.company_name,
            job.description,
            resume.work_mode_preference,
            resume.preferred_locations,
        )
        results.append(
            {
                "job": _serialize_job(j),
                "score": result["score"],
                "reason": result["reason"],
                "matched_skills": result["matched_skills"],
                "missing_skills": result["missing_skills"],
            }
        )
        # Small delay to avoid hammering the API
        await asyncio.sleep(0.1)

    results.sort(key=lambda r: r["score"], reverse=True)
    return results


def _serialize_job(job: JobOpportunity) -> dict:
    return {
        "id": job.id,
        "slug": job.external_id or str(job.id),
        "source_slug": job.source_slug or "manual",
        "source_platform": job.source_platform,
        "title": job.title,
        "company": job.company_name,
        "company_name": job.company_name,
        "location": job.location,
        "work_arrangement": job.work_arrangement,
        "remote": job.work_arrangement == "remote",
        "employment_type": job.employment_type,
        "experience_level": job.experience_level,
        "salary_info": job.salary_info,
        "tags": job.skills or [],
        "job_types": [job.employment_type] if job.employment_type else [],
        "apply_link": job.apply_url,
        "apply_url": job.apply_url,
        "attribution_text": job.attribution_text or f"Via {job.source_platform}",
        "attribution_url": job.attribution_url,
        "description": job.description,
        "posted_date": job.posted_date.isoformat() if job.posted_date else None,
        "eligibility_notes": job.eligibility_notes,
        "dedupe_key": job.dedupe_key,
        "created_at": job.created_at.isoformat() if job.created_at else None,
    }