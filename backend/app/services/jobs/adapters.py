from __future__ import annotations

from datetime import date, datetime, timezone
import re

import httpx

from app.services.jobs.base import (
    JobSourceAdapter,
    NormalizedJob,
    safe_http_url,
    strip_html_snippet,
)

ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"
JOBICY_URL = "https://jobicy.com/api/v2/remote-jobs"
REMOTEOK_URL = "https://remoteok.com/api"


def _parse_date(raw: object) -> date | None:
    if raw is None:
        return None
    if isinstance(raw, (int, float)):
        try:
            return datetime.fromtimestamp(raw, tz=timezone.utc).date()
        except (OSError, OverflowError, ValueError):
            return None
    if isinstance(raw, str):
        text = raw.strip()
        if not text:
            return None
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).date()
        except ValueError:
            try:
                return date.fromisoformat(text[:10])
            except ValueError:
                return None
    return None


def _format_salary_range(min_val: object, max_val: object, currency: object = "USD") -> str | None:
    try:
        lo = int(float(min_val)) if min_val not in (None, "", 0, "0") else None
        hi = int(float(max_val)) if max_val not in (None, "", 0, "0") else None
    except (TypeError, ValueError):
        return None
    cur = str(currency or "USD").strip().upper()[:8] or "USD"
    if lo and hi:
        return f"{cur} {lo:,} - {hi:,}"
    if lo:
        return f"{cur} {lo:,}+"
    if hi:
        return f"Up to {cur} {hi:,}"
    return None


class ArbeitnowAdapter:
    slug = "arbeitnow"
    platform = "Arbeitnow"
    attribution_text = "Via Arbeitnow"
    attribution_url = "https://www.arbeitnow.com"

    async def fetch(
        self,
        client: httpx.AsyncClient,
        *,
        query: str = "",
        location: str = "",
        remote_only: bool = False,
        visa_sponsorship: bool = False,
        page: int = 1,
    ) -> list[NormalizedJob]:
        params: dict[str, str | int] = {"page": max(1, page)}
        if visa_sponsorship:
            params["visa_sponsorship"] = "true"

        resp = await client.get(ARBEITNOW_URL, params=params)
        resp.raise_for_status()
        payload = resp.json()
        raw_jobs = payload.get("data", []) if isinstance(payload, dict) else []

        results: list[NormalizedJob] = []
        for item in raw_jobs:
            if not isinstance(item, dict):
                continue
            apply_url = safe_http_url(item.get("url"))
            title = str(item.get("title") or "").strip()
            company = str(item.get("company_name") or "").strip()
            if not apply_url or not title or not company:
                continue

            is_remote = bool(item.get("remote"))
            work_arrangement = "remote" if is_remote else "onsite"
            job_types = item.get("job_types") or []
            employment_type = str(job_types[0]).lower()[:50] if isinstance(job_types, list) and job_types else None
            tags = [str(t).strip()[:40] for t in (item.get("tags") or []) if str(t).strip()][:15]

            results.append(
                NormalizedJob(
                    source_slug=self.slug,
                    source_platform=self.platform,
                    external_id=str(item.get("slug") or "")[:255] or None,
                    title=title,
                    company_name=company,
                    location=str(item.get("location") or ("Remote" if is_remote else "")).strip() or None,
                    work_arrangement=work_arrangement,
                    employment_type=employment_type,
                    salary_info=None,
                    apply_url=apply_url,
                    attribution_text=self.attribution_text,
                    attribution_url=self.attribution_url,
                    description=strip_html_snippet(item.get("description")),
                    posted_date=_parse_date(item.get("created_at")),
                    skills=tags,
                )
            )
        return results


class JobicyAdapter:
    slug = "jobicy"
    platform = "Jobicy"
    attribution_text = "Via Jobicy"
    attribution_url = "https://jobicy.com"

    async def fetch(
        self,
        client: httpx.AsyncClient,
        *,
        query: str = "",
        location: str = "",
        remote_only: bool = False,
        visa_sponsorship: bool = False,
        page: int = 1,
    ) -> list[NormalizedJob]:
        params: dict[str, str | int] = {"count": 50}
        clean_tag = re.sub(r"[^a-zA-Z0-9+-]", "", (query or "").strip().split(" ")[0])
        if clean_tag:
            params["tag"] = clean_tag.lower()

        resp = await client.get(JOBICY_URL, params=params)
        resp.raise_for_status()
        payload = resp.json()
        raw_jobs = payload.get("jobs", []) if isinstance(payload, dict) else []

        results: list[NormalizedJob] = []
        for item in raw_jobs:
            if not isinstance(item, dict):
                continue
            apply_url = safe_http_url(item.get("url"))
            title = str(item.get("jobTitle") or "").strip()
            company = str(item.get("companyName") or "").strip()
            if not apply_url or not title or not company:
                continue

            job_type_raw = item.get("jobType")
            if isinstance(job_type_raw, list):
                employment_type = str(job_type_raw[0]).lower()[:50] if job_type_raw else None
            else:
                employment_type = str(job_type_raw).lower()[:50] if job_type_raw else None

            industry = item.get("jobIndustry")
            skills = (
                [str(s).strip()[:40] for s in industry if str(s).strip()][:15]
                if isinstance(industry, list)
                else ([str(industry).strip()[:40]] if industry else [])
            )

            results.append(
                NormalizedJob(
                    source_slug=self.slug,
                    source_platform=self.platform,
                    external_id=str(item.get("id") or "")[:255] or None,
                    title=title,
                    company_name=company,
                    location=str(item.get("jobGeo") or "Remote").strip() or "Remote",
                    work_arrangement="remote",
                    employment_type=employment_type,
                    experience_level=str(item.get("jobLevel") or "").lower()[:50] or None,
                    salary_info=_format_salary_range(
                        item.get("annualSalaryMin"),
                        item.get("annualSalaryMax"),
                        item.get("salaryCurrency"),
                    ),
                    apply_url=apply_url,
                    attribution_text=self.attribution_text,
                    attribution_url=self.attribution_url,
                    description=strip_html_snippet(
                        item.get("jobDescription") or item.get("jobExcerpt")
                    ),
                    posted_date=_parse_date(item.get("pubDate")),
                    skills=skills,
                )
            )
        return results


class RemoteOKAdapter:
    slug = "remoteok"
    platform = "RemoteOK"
    attribution_text = "Via RemoteOK"
    attribution_url = "https://remoteok.com"

    async def fetch(
        self,
        client: httpx.AsyncClient,
        *,
        query: str = "",
        location: str = "",
        remote_only: bool = False,
        visa_sponsorship: bool = False,
        page: int = 1,
    ) -> list[NormalizedJob]:
        resp = await client.get(REMOTEOK_URL)
        resp.raise_for_status()
        payload = resp.json()
        if not isinstance(payload, list):
            return []

        results: list[NormalizedJob] = []
        for item in payload:
            # RemoteOK's first element is a legal/attribution notice object without position/company.
            if not isinstance(item, dict) or not item.get("position") or not item.get("company"):
                continue
            apply_url = safe_http_url(item.get("apply_url") or item.get("url"))
            title = str(item.get("position") or "").strip()
            company = str(item.get("company") or "").strip()
            if not apply_url or not title or not company:
                continue

            tags = [str(t).strip()[:40] for t in (item.get("tags") or []) if str(t).strip()][:15]
            results.append(
                NormalizedJob(
                    source_slug=self.slug,
                    source_platform=self.platform,
                    external_id=str(item.get("id") or item.get("slug") or "")[:255] or None,
                    title=title,
                    company_name=company,
                    location=str(item.get("location") or "Remote").strip() or "Remote",
                    work_arrangement="remote",
                    salary_info=_format_salary_range(item.get("salary_min"), item.get("salary_max"), "USD"),
                    apply_url=apply_url,
                    attribution_text=self.attribution_text,
                    attribution_url=self.attribution_url,
                    description=strip_html_snippet(item.get("description")),
                    posted_date=_parse_date(item.get("date") or item.get("epoch")),
                    skills=tags,
                )
            )
        return results


ADAPTER_REGISTRY: dict[str, JobSourceAdapter] = {
    "arbeitnow": ArbeitnowAdapter(),
    "jobicy": JobicyAdapter(),
    "remoteok": RemoteOKAdapter(),
}
