from datetime import datetime, timedelta, timezone
import httpx
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.db.session import Base
from app.models.models import JobOpportunity
from app.services.jobs.adapters import ArbeitnowAdapter, JobicyAdapter, RemoteOKAdapter
from app.services.jobs.base import (
    NormalizedJob,
    canonicalize_url,
    deduplicate_jobs,
    safe_http_url,
    strip_html_snippet,
)
from app.services.jobs.service import search_cached_jobs, upsert_cached_jobs


@pytest.fixture()
def db_session():
    engine = create_engine("sqlite:///:memory:", connect_args={"check_same_thread": False})
    Base.metadata.create_all(bind=engine)
    Session = sessionmaker(bind=engine)
    db = Session()
    try:
        yield db
    finally:
        db.close()


def test_safe_http_url_and_canonicalize():
    assert safe_http_url("https://example.com/jobs/1?utm_source=x") == "https://example.com/jobs/1?utm_source=x"
    assert safe_http_url("javascript:alert(1)") is None
    assert safe_http_url("data:text/html,hi") is None
    assert canonicalize_url("HTTPS://Example.com/jobs/1/?utm_source=foo&ref=bar") == "https://example.com/jobs/1"


def test_strip_html_snippet():
    raw = "<p>Hello <strong>World</strong> &amp; Co.</p><script>x</script>"
    cleaned = strip_html_snippet(raw, max_len=25)
    assert cleaned is not None
    assert "<p>" not in cleaned
    assert len(cleaned) <= 25


@pytest.mark.anyio
async def test_arbeitnow_jobicy_remoteok_adapters():
    def handler(request: httpx.Request) -> httpx.Response:
        url = str(request.url)
        if "arbeitnow.com" in url:
            return httpx.Response(200, json={
                "data": [{
                    "slug": "be-1",
                    "title": "Backend Engineer",
                    "company_name": "Acme Corp",
                    "location": "Berlin",
                    "remote": True,
                    "tags": ["python", "fastapi"],
                    "job_types": ["full-time"],
                    "url": "https://arbeitnow.com/jobs/be-1",
                    "description": "<p>Build APIs</p>",
                    "created_at": 1735689600,
                }]
            })
        if "jobicy.com" in url:
            return httpx.Response(200, json={
                "jobs": [{
                    "id": 42,
                    "jobTitle": "Backend Engineer",
                    "companyName": "Acme Corp",
                    "jobGeo": "Anywhere",
                    "jobType": "full-time",
                    "jobLevel": "Senior",
                    "annualSalaryMin": 90000,
                    "annualSalaryMax": 120000,
                    "salaryCurrency": "USD",
                    "url": "https://jobicy.com/jobs/42",
                    "pubDate": "2026-12-20T00:00:00Z",
                    "jobExcerpt": "<p>Remote Python role</p>",
                    "jobIndustry": ["Engineering"],
                }]
            })
        if "remoteok.com" in url:
            return httpx.Response(200, json=[
                {"legal": "RemoteOK attribution notice"},
                {
                    "id": "99",
                    "position": "Frontend Engineer",
                    "company": "Beta Labs",
                    "location": "Worldwide",
                    "tags": ["react", "typescript"],
                    "salary_min": 80000,
                    "salary_max": 110000,
                    "apply_url": "https://remoteok.com/remote-jobs/99",
                    "date": "2026-12-21T10:00:00Z",
                    "description": "<p>React UI</p>",
                },
            ])
        return httpx.Response(404)

    transport = httpx.MockTransport(handler)
    async with httpx.AsyncClient(transport=transport) as client:
        a = await ArbeitnowAdapter().fetch(client, query="backend")
        j = await JobicyAdapter().fetch(client, query="backend")
        r = await RemoteOKAdapter().fetch(client, query="frontend")

    assert len(a) == 1 and a[0].source_slug == "arbeitnow" and a[0].attribution_url == "https://www.arbeitnow.com"
    assert len(j) == 1 and j[0].source_slug == "jobicy" and j[0].salary_info == "USD 90,000 - 120,000"
    assert len(r) == 1 and r[0].source_slug == "remoteok" and r[0].attribution_url == "https://remoteok.com"

    deduped = deduplicate_jobs([*a, *j, *r])
    assert len(deduped) == 2
    acme = next(item for item in deduped if item.company_name == "Acme Corp")
    assert acme.salary_info == "USD 90,000 - 120,000"
    assert "python" in acme.skills and "Engineering" in acme.skills


def test_upsert_cached_jobs_prunes_expired_and_caps_rows(db_session):
    expired = JobOpportunity(
        source_slug="arbeitnow",
        dedupe_key="expired-key",
        title="Old Role",
        company_name="Old Co",
        source_platform="Arbeitnow",
        apply_url="https://example.com/old",
        fetched_at=datetime.now(timezone.utc) - timedelta(hours=2),
        expires_at=datetime.now(timezone.utc) - timedelta(hours=1),
    )
    db_session.add(expired)
    db_session.commit()

    jobs = [
        NormalizedJob(
            source_slug="jobicy",
            source_platform="Jobicy",
            title=f"Engineer {i}",
            company_name=f"Company {i}",
            apply_url=f"https://jobicy.com/jobs/{i}",
            attribution_text="Via Jobicy",
            attribution_url="https://jobicy.com",
            work_arrangement="remote",
        )
        for i in range(4)
    ]

    upsert_cached_jobs(db_session, jobs, ttl_seconds=1800, max_rows=3)
    remaining = db_session.query(JobOpportunity).all()
    assert len(remaining) == 3
    assert all(r.dedupe_key != "expired-key" for r in remaining)

    found = search_cached_jobs(db_session, query="Engineer", fresh_only=True)
    assert len(found) == 3
