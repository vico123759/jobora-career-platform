"""Tests for Resume service and models."""
from app.models.models import Resume
from app.schemas.schemas import ResumeCreate, ResumeUpdate


def test_resume_model_fields():
    """Verify Resume model has all required fields."""
    expected_fields = {
        "id", "user_id", "title", "source_type", "parsed_text",
        "structured_json", "work_mode_preference", "preferred_locations",
        "is_default", "created_at", "updated_at",
    }
    actual_fields = {c.name for c in Resume.__table__.columns}
    assert expected_fields == actual_fields


def test_resume_create_schema():
    """Verify ResumeCreate schema validates correctly."""
    r = ResumeCreate(
        title="My Resume",
        source_type="builder",
        parsed_text="Software Engineer",
        structured_json={"skills": ["Python"]},
        work_mode_preference="remote",
        preferred_locations=["New York", "Remote"],
        is_default=True,
    )
    assert r.title == "My Resume"
    assert r.source_type == "builder"
    assert r.work_mode_preference == "remote"
    assert r.preferred_locations == ["New York", "Remote"]
    assert r.is_default is True


def test_resume_create_invalid_source_type():
    """Verify invalid source_type raises validation error."""
    from pydantic import ValidationError
    try:
        ResumeCreate(
            title="Test",
            source_type="invalid",
        )
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass


def test_resume_create_invalid_work_mode():
    """Verify invalid work_mode_preference raises validation error."""
    from pydantic import ValidationError
    try:
        ResumeCreate(
            title="Test",
            source_type="builder",
            work_mode_preference="invalid",
        )
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass


def test_application_create_with_resume_fields():
    """Verify ApplicationCreate accepts new outreach fields."""
    from app.schemas.schemas import ApplicationCreate
    a = ApplicationCreate(
        company_name="Acme Corp",
        job_title="Engineer",
        match_score=0.85,
        recruiter_email="recruiter@acme.com",
        email_subject="Application for Engineer role",
        email_draft="Dear hiring manager...",
        resume_id=1,
    )
    assert a.match_score == 0.85
    assert a.recruiter_email == "recruiter@acme.com"
    assert a.email_subject == "Application for Engineer role"
    assert a.email_draft == "Dear hiring manager..."
    assert a.resume_id == 1


def test_application_update_match_score_range():
    """Verify match_score is constrained to 0.0-1.0."""
    from pydantic import ValidationError
    from app.schemas.schemas import ApplicationUpdate
    try:
        ApplicationUpdate(match_score=1.5)
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass

    try:
        ApplicationUpdate(match_score=-0.1)
        assert False, "Should have raised ValidationError"
    except ValidationError:
        pass

    # Valid values should work
    ApplicationUpdate(match_score=0.0)
    ApplicationUpdate(match_score=1.0)
    ApplicationUpdate(match_score=0.5)