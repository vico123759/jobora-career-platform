from __future__ import annotations

import hashlib
import html
import re
from dataclasses import dataclass, field
from datetime import date
from typing import Protocol
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx

_TAG_RE = re.compile(r"<[^>]+>")
_WS_RE = re.compile(r"\s+")
_TRACKING_PARAM_PREFIXES = ("utm_", "ref", "source", "fbclid", "gclid")


def safe_http_url(url: str | None) -> str | None:
    """Allow only http/https URLs; reject javascript:, data:, or malformed strings."""
    if not url or not isinstance(url, str):
        return None
    cleaned = url.strip()
    if not cleaned:
        return None
    parsed = urlsplit(cleaned)
    if parsed.scheme.lower() not in ("http", "https") or not parsed.netloc:
        return None
    return cleaned[:1000]


def canonicalize_url(url: str) -> str:
    """Normalize URL for cross-source deduplication (strip tracking params & trailing slash)."""
    parsed = urlsplit(url.strip())
    kept_params = [
        (k, v)
        for k, v in parse_qsl(parsed.query, keep_blank_values=False)
        if not k.lower().startswith(_TRACKING_PARAM_PREFIXES)
    ]
    path = parsed.path.rstrip("/") or "/"
    return urlunsplit((
        parsed.scheme.lower(),
        parsed.netloc.lower(),
        path,
        urlencode(kept_params),
        "",
    ))


def strip_html_snippet(raw: str | None, max_len: int = 3000) -> str | None:
    """Convert HTML job descriptions into clean, bounded plain text."""
    if not raw or not isinstance(raw, str):
        return None
    unescaped = html.unescape(raw)
    no_tags = _TAG_RE.sub(" ", unescaped)
    collapsed = _WS_RE.sub(" ", no_tags).strip()
    if not collapsed:
        return None
    return collapsed[:max_len]


def _norm_token(value: str | None) -> str:
    if not value:
        return ""
    return _WS_RE.sub(" ", re.sub(r"[^a-z0-9\s]", " ", value.lower())).strip()


def compute_dedupe_key(
    company_name: str,
    title: str,
    work_arrangement: str | None = None,
) -> str:
    """Deterministic SHA-256 key for cross-provider deduplication."""
    payload = f"{_norm_token(company_name)}|{_norm_token(title)}|{_norm_token(work_arrangement or 'unknown')}"
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


@dataclass
class NormalizedJob:
    source_slug: str
    source_platform: str
    title: str
    company_name: str
    apply_url: str
    attribution_text: str
    attribution_url: str
    external_id: str | None = None
    location: str | None = None
    work_arrangement: str | None = None  # remote, hybrid, onsite
    employment_type: str | None = None
    experience_level: str | None = None
    salary_info: str | None = None
    posted_date: date | None = None
    description: str | None = None
    skills: list[str] = field(default_factory=list)
    eligibility_notes: str | None = None
    dedupe_key: str = ""

    def __post_init__(self) -> None:
        self.title = self.title.strip()[:255]
        self.company_name = self.company_name.strip()[:200]
        if self.location:
            self.location = self.location.strip()[:200]
        if self.salary_info:
            self.salary_info = self.salary_info.strip()[:120]
        if not self.dedupe_key:
            self.dedupe_key = compute_dedupe_key(
                self.company_name,
                self.title,
                self.work_arrangement,
            )


def _richness_score(job: NormalizedJob) -> int:
    score = 0
    if job.salary_info:
        score += 3
    if job.description:
        score += 2
    if job.skills:
        score += 1
    if job.posted_date:
        score += 1
    return score


def deduplicate_jobs(jobs: list[NormalizedJob]) -> list[NormalizedJob]:
    """Deduplicate jobs by canonical apply_url or dedupe_key, merging missing metadata."""
    by_dedupe: dict[str, NormalizedJob] = {}
    url_to_dedupe: dict[str, str] = {}

    for job in jobs:
        canon_url = canonicalize_url(job.apply_url)
        existing_key = url_to_dedupe.get(canon_url) or (
            job.dedupe_key if job.dedupe_key in by_dedupe else None
        )
        if existing_key is None:
            by_dedupe[job.dedupe_key] = job
            url_to_dedupe[canon_url] = job.dedupe_key
            continue

        current = by_dedupe[existing_key]
        # Prefer richer record as primary, but backfill missing fields from the other.
        primary, secondary = (
            (job, current) if _richness_score(job) > _richness_score(current) else (current, job)
        )
        if not primary.salary_info and secondary.salary_info:
            primary.salary_info = secondary.salary_info
        if not primary.description and secondary.description:
            primary.description = secondary.description
        if not primary.location and secondary.location:
            primary.location = secondary.location
        if not primary.posted_date and secondary.posted_date:
            primary.posted_date = secondary.posted_date
        if secondary.skills:
            merged = list(dict.fromkeys([*primary.skills, *secondary.skills]))[:15]
            primary.skills = merged

        by_dedupe[existing_key] = primary
        url_to_dedupe[canon_url] = existing_key

    return list(by_dedupe.values())


class JobSourceAdapter(Protocol):
    slug: str
    platform: str
    attribution_text: str
    attribution_url: str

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
        ...
