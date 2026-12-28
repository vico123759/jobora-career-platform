from app.services.jobs.base import (
    NormalizedJob,
    canonicalize_url,
    compute_dedupe_key,
    deduplicate_jobs,
    safe_http_url,
    strip_html_snippet,
)
from app.services.jobs.adapters import (
    ADAPTER_REGISTRY,
    ArbeitnowAdapter,
    JobicyAdapter,
    RemoteOKAdapter,
)
from app.services.jobs.service import (
    search_cached_jobs,
    search_jobs_unified,
    upsert_cached_jobs,
)

__all__ = [
    "ADAPTER_REGISTRY",
    "ArbeitnowAdapter",
    "JobicyAdapter",
    "NormalizedJob",
    "RemoteOKAdapter",
    "canonicalize_url",
    "compute_dedupe_key",
    "deduplicate_jobs",
    "safe_http_url",
    "search_cached_jobs",
    "search_jobs_unified",
    "strip_html_snippet",
    "upsert_cached_jobs",
]
