from __future__ import annotations

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import httpx
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models.models import JobOpportunity
from app.services.jobs.adapters import ADAPTER_REGISTRY
from app.services.jobs.base import NormalizedJob, deduplicate_jobs

logger = logging.getLogger("jobora.jobs")


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _apply_filters(
    db_query,
    *,
    query: str = "",
    location: str = "",
    work_arrangement: str = "",
    remote_only: bool = False,
    source: str = "",
):
    db_query = db_query.filter(JobOpportunity.is_active == True)
    if source:
        db_query = db_query.filter(JobOpportunity.source_slug == source.strip().lower())
    if remote_only:
        db_query = db_query.filter(JobOpportunity.work_arrangement == "remote")
    elif work_arrangement:
        db_query = db_query.filter(JobOpportunity.work_arrangement == work_arrangement.strip().lower())
    if location:
        loc_like = f"%{location.strip()}%"
        loc_lower = location.strip().lower()
        if loc_lower in ("remote", "anywhere"):
            db_query = db_query.filter(
                or_(
                    JobOpportunity.location.ilike(loc_like),
                    JobOpportunity.work_arrangement == "remote",
                )
            )
        else:
            db_query = db_query.filter(JobOpportunity.location.ilike(loc_like))
    if query:
        q_like = f"%{query.strip()}%"
        db_query = db_query.filter(
            or_(
                JobOpportunity.title.ilike(q_like),
                JobOpportunity.company_name.ilike(q_like),
                JobOpportunity.location.ilike(q_like),
                JobOpportunity.description.ilike(q_like),
            )
        )
    return db_query


def search_cached_jobs(
    db: Session,
    *,
    query: str = "",
    location: str = "",
    work_arrangement: str = "",
    remote_only: bool = False,
    source: str = "",
    fresh_only: bool = False,
    limit: int = 50,
) -> list[JobOpportunity]:
    q = _apply_filters(
        db.query(JobOpportunity),
        query=query,
        location=location,
        work_arrangement=work_arrangement,
        remote_only=remote_only,
        source=source,
    )
    if fresh_only:
        now = _utcnow()
        q = q.filter(JobOpportunity.expires_at.isnot(None), JobOpportunity.expires_at > now)
    return (
        q.order_by(JobOpportunity.fetched_at.desc(), JobOpportunity.created_at.desc())
        .limit(limit)
        .all()
    )


def upsert_cached_jobs(
    db: Session,
    jobs: list[NormalizedJob],
    *,
    ttl_seconds: int | None = None,
    max_rows: int | None = None,
) -> int:
    """Persist deduplicated jobs into Neon/SQLite with TTL expiration and bounded row cap."""
    ttl = ttl_seconds if ttl_seconds is not None else settings.JOBS_CACHE_TTL_SECONDS
    cap = max_rows if max_rows is not None else settings.JOBS_CACHE_MAX_ROWS
    now = _utcnow()
    expires = now + timedelta(seconds=ttl)

    deduped = deduplicate_jobs(jobs)
    if not deduped:
        return 0

    keys = [j.dedupe_key for j in deduped]
    urls = [j.apply_url for j in deduped]
    existing_rows = (
        db.query(JobOpportunity)
        .filter(or_(JobOpportunity.dedupe_key.in_(keys), JobOpportunity.apply_url.in_(urls)))
        .all()
    )
    by_key = {r.dedupe_key: r for r in existing_rows if r.dedupe_key}
    by_url = {r.apply_url: r for r in existing_rows if r.apply_url}

    saved_count = 0
    for job in deduped:
        row = by_key.get(job.dedupe_key) or by_url.get(job.apply_url)
        if row is None:
            row = JobOpportunity(
                source_slug=job.source_slug,
                external_id=job.external_id,
                dedupe_key=job.dedupe_key,
                title=job.title,
                company_name=job.company_name,
                location=job.location,
                work_arrangement=job.work_arrangement,
                employment_type=job.employment_type,
                experience_level=job.experience_level,
                salary_info=job.salary_info,
                source_platform=job.source_platform,
                apply_url=job.apply_url,
                attribution_text=job.attribution_text,
                attribution_url=job.attribution_url,
                description=job.description,
                posted_date=job.posted_date,
                eligibility_notes=job.eligibility_notes,
                skills=job.skills,
                is_active=True,
                fetched_at=now,
                expires_at=expires,
            )
            db.add(row)
            by_key[job.dedupe_key] = row
            by_url[job.apply_url] = row
        else:
            row.source_slug = job.source_slug
            row.external_id = job.external_id or row.external_id
            row.dedupe_key = row.dedupe_key or job.dedupe_key
            row.title = job.title
            row.company_name = job.company_name
            row.location = job.location or row.location
            row.work_arrangement = job.work_arrangement or row.work_arrangement
            row.employment_type = job.employment_type or row.employment_type
            row.experience_level = job.experience_level or row.experience_level
            row.salary_info = job.salary_info or row.salary_info
            row.source_platform = job.source_platform
            row.attribution_text = job.attribution_text
            row.attribution_url = job.attribution_url
            row.description = job.description or row.description
            row.posted_date = job.posted_date or row.posted_date
            row.skills = job.skills or row.skills
            row.is_active = True
            row.fetched_at = now
            row.expires_at = expires
        saved_count += 1

    # Prune expired rows first, then enforce Neon storage row cap.
    db.query(JobOpportunity).filter(
        JobOpportunity.expires_at.isnot(None),
        JobOpportunity.expires_at < now,
    ).delete(synchronize_session=False)

    total_rows = db.query(JobOpportunity).count()
    if total_rows > cap:
        excess = total_rows - cap
        oldest_ids = [
            r[0]
            for r in db.query(JobOpportunity.id)
            .order_by(JobOpportunity.fetched_at.asc(), JobOpportunity.created_at.asc())
            .limit(excess)
            .all()
        ]
        if oldest_ids:
            db.query(JobOpportunity).filter(JobOpportunity.id.in_(oldest_ids)).delete(
                synchronize_session=False
            )

    db.commit()
    return saved_count


def serialize_job(row: JobOpportunity) -> dict:
    return {
        "id": row.id,
        "slug": row.external_id or str(row.id),
        "source_slug": row.source_slug or "manual",
        "source_platform": row.source_platform,
        "title": row.title,
        "company": row.company_name,
        "company_name": row.company_name,
        "location": row.location,
        "work_arrangement": row.work_arrangement,
        "remote": row.work_arrangement == "remote",
        "employment_type": row.employment_type,
        "experience_level": row.experience_level,
        "salary_info": row.salary_info,
        "tags": row.skills or [],
        "job_types": [row.employment_type] if row.employment_type else [],
        "apply_link": row.apply_url,
        "apply_url": row.apply_url,
        "attribution_text": row.attribution_text or f"Via {row.source_platform}",
        "attribution_url": row.attribution_url,
        "description": row.description,
        "posted_date": row.posted_date.isoformat() if row.posted_date else None,
        "eligibility_notes": row.eligibility_notes,
        "dedupe_key": row.dedupe_key,
        "created_at": row.created_at.isoformat() if row.created_at else None,
    }


async def search_jobs_unified(
    db: Session,
    *,
    query: str = "",
    location: str = "",
    work_arrangement: str = "",
    remote_only: bool = False,
    visa_sponsorship: bool = False,
    sources: list[str] | None = None,
    page: int = 1,
    refresh: bool = False,
) -> dict:
    selected_slugs = [s for s in (sources or list(ADAPTER_REGISTRY.keys())) if s in ADAPTER_REGISTRY]
    if not selected_slugs:
        selected_slugs = list(ADAPTER_REGISTRY.keys())

    source_filter = selected_slugs[0] if len(selected_slugs) == 1 else ""

    if not refresh:
        cached = search_cached_jobs(
            db,
            query=query,
            location=location,
            work_arrangement=work_arrangement,
            remote_only=remote_only,
            source=source_filter,
            fresh_only=True,
            limit=50,
        )
        if cached:
            serialized = [serialize_job(r) for r in cached]
            attributions = _collect_attributions(serialized)
            return {
                "count": len(serialized),
                "jobs": serialized,
                "cache_hit": True,
                "stale_fallback": False,
                "sources": {slug: {"status": "cached", "count": sum(1 for j in serialized if j["source_slug"] == slug)} for slug in selected_slugs},
                "attributions": attributions,
            }

    timeout = httpx.Timeout(settings.JOBS_FETCH_TIMEOUT_SECONDS, connect=6.0)
    headers = {"User-Agent": settings.JOBS_USER_AGENT, "Accept": "application/json"}

    async with httpx.AsyncClient(timeout=timeout, headers=headers, follow_redirects=True) as client:
        tasks = [
            ADAPTER_REGISTRY[slug].fetch(
                client,
                query=query,
                location=location,
                remote_only=remote_only,
                visa_sponsorship=visa_sponsorship,
                page=page,
            )
            for slug in selected_slugs
        ]
        raw_results = await asyncio.gather(*tasks, return_exceptions=True)

    collected: list[NormalizedJob] = []
    source_status: dict[str, dict] = {}
    for slug, outcome in zip(selected_slugs, raw_results):
        if isinstance(outcome, Exception):
            logger.warning("Job adapter %s failed: %s", slug, type(outcome).__name__)
            source_status[slug] = {"status": "error", "count": 0}
        else:
            collected.extend(outcome)
            source_status[slug] = {"status": "ok", "count": len(outcome)}

    if collected:
        upsert_cached_jobs(db, collected)

    rows = search_cached_jobs(
        db,
        query=query,
        location=location,
        work_arrangement=work_arrangement,
        remote_only=remote_only,
        source=source_filter,
        fresh_only=False,
        limit=50,
    )
    stale_fallback = not collected and bool(rows)
    serialized = [serialize_job(r) for r in rows]
    return {
        "count": len(serialized),
        "jobs": serialized,
        "cache_hit": False,
        "stale_fallback": stale_fallback,
        "sources": source_status,
        "attributions": _collect_attributions(serialized),
    }


def _collect_attributions(jobs: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    for j in jobs:
        platform = j.get("source_platform") or "Unknown"
        if platform not in seen:
            seen[platform] = {
                "platform": platform,
                "text": j.get("attribution_text") or f"Via {platform}",
                "url": j.get("attribution_url"),
            }
    return list(seen.values())
