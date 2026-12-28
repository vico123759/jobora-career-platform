"""Phase 4 tests: matching filtering, outreach service, schemas."""
from app.models.models import Resume, JobOpportunity
from app.services.matching.service import _matches_work_mode, _matches_location, filter_jobs_for_resume
from sqlalchemy.orm import configure_mappers

configure_mappers()


def test_matches_work_mode_remote():
    assert _matches_work_mode("remote", "remote") is True
    assert _matches_work_mode("onsite", "remote") is False
    assert _matches_work_mode("hybrid", "remote") is False
    assert _matches_work_mode(None, "remote") is False


def test_matches_work_mode_hybrid():
    assert _matches_work_mode("hybrid", "hybrid") is True
    assert _matches_work_mode("remote", "hybrid") is True
    assert _matches_work_mode("onsite", "hybrid") is False


def test_matches_work_mode_onsite():
    assert _matches_work_mode("onsite", "onsite") is True
    assert _matches_work_mode("remote", "onsite") is False


def test_matches_work_mode_any():
    assert _matches_work_mode("remote", "any") is True
    assert _matches_work_mode("onsite", "any") is True
    assert _matches_work_mode("hybrid", "any") is True


def test_matches_work_mode_none_pref():
    assert _matches_work_mode("remote", None) is True
    assert _matches_work_mode("onsite", None) is True


def test_matches_location():
    assert _matches_location("New York, NY", ["New York"]) is True
    assert _matches_location("San Francisco, CA", ["new york"]) is False
    assert _matches_location("Remote, USA", ["remote"]) is True
    assert _matches_location("Berlin, Germany", []) is True
    assert _matches_location(None, ["New York"]) is False


def test_filter_jobs_for_resume():
    resume = Resume(
        id=1, user_id=1, title="Test Resume", source_type="builder",
        work_mode_preference="remote",
        preferred_locations=["New York"],
        is_default=False,
    )
    jobs = [
        JobOpportunity(id=1, title="Job 1", company_name="A", location="New York, NY", work_arrangement="remote", source_platform="test", apply_url="http://a.com/1"),
        JobOpportunity(id=2, title="Job 2", company_name="B", location="London, UK", work_arrangement="onsite", source_platform="test", apply_url="http://b.com/2"),
        JobOpportunity(id=3, title="Job 3", company_name="C", location="Remote", work_arrangement="hybrid", source_platform="test", apply_url="http://c.com/3"),
    ]
    filtered = filter_jobs_for_resume(jobs, resume)
    assert len(filtered) == 1
    assert filtered[0].id == 1
