"""Resume service: CRUD + default toggle for parsed resumes."""

from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.models.models import Resume
from app.schemas.schemas import ResumeCreate, ResumeUpdate
from app.services.resume_parser import get_parser_for_filename


class ResumeService:
    """Service layer for resume CRUD and parsing."""

    def __init__(self, db: Session):
        self.db = db

    def create_from_upload(
        self,
        user_id: int,
        title: str,
        file_bytes: bytes,
        filename: str,
    ) -> Resume:
        """Parse an uploaded resume file in memory and persist it.

        Never writes raw file bytes to disk.
        """
        parser = get_parser_for_filename(filename)
        if parser is None:
            raise ValueError(f"Unsupported file type: {filename}")

        parsed = parser.parse(file_bytes, filename)

        # If user has no default resume yet, make this one default
        existing_default = (
            self.db.query(Resume)
            .filter(Resume.user_id == user_id, Resume.is_default == True)
            .first()
        )
        is_default = existing_default is None

        resume = Resume(
            user_id=user_id,
            title=title,
            source_type="upload",
            parsed_text=parsed.parsed_text,
            structured_json=parsed.structured_json,
            work_mode_preference=parsed.work_mode_preference,
            preferred_locations=parsed.preferred_locations,
            is_default=is_default,
        )
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def create_from_builder(
        self,
        user_id: int,
        title: str,
        parsed_text: str | None,
        structured_json: dict | None,
        work_mode_preference: str | None,
        preferred_locations: list[str] | None,
        is_default: bool = False,
    ) -> Resume:
        """Create a resume from builder input (no file parsing)."""
        # If setting as default, unset any existing default
        if is_default:
            self.db.query(Resume).filter(
                Resume.user_id == user_id, Resume.is_default == True
            ).update({"is_default": False})

        resume = Resume(
            user_id=user_id,
            title=title,
            source_type="builder",
            parsed_text=parsed_text,
            structured_json=structured_json,
            work_mode_preference=work_mode_preference,
            preferred_locations=preferred_locations,
            is_default=is_default,
        )
        self.db.add(resume)
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def get_by_id(self, resume_id: int, user_id: int) -> Resume | None:
        """Get a resume by ID, scoped to user."""
        return (
            self.db.query(Resume)
            .filter(Resume.id == resume_id, Resume.user_id == user_id)
            .first()
        )

    def list_for_user(self, user_id: int) -> list[Resume]:
        """List all resumes for a user."""
        return (
            self.db.query(Resume)
            .filter(Resume.user_id == user_id)
            .order_by(Resume.is_default.desc(), Resume.created_at.desc())
            .all()
        )

    def set_default(self, resume_id: int, user_id: int) -> Resume | None:
        """Set a resume as the user's default, unsetting any previous default."""
        resume = self.get_by_id(resume_id, user_id)
        if not resume:
            return None

        # Unset existing default
        self.db.query(Resume).filter(
            Resume.user_id == user_id, Resume.is_default == True
        ).update({"is_default": False})

        resume.is_default = True
        self.db.commit()
        self.db.refresh(resume)
        return resume

    def update(self, resume_id: int, user_id: int, payload: ResumeUpdate) -> Resume | None:
        """Update a resume's fields."""
        resume = self.get_by_id(resume_id, user_id)
        if not resume:
            return None

        data = payload.model_dump(exclude_unset=True)
        for k, v in data.items():
            setattr(resume, k, v)

        self.db.commit()
        self.db.refresh(resume)
        return resume

    def delete(self, resume_id: int, user_id: int) -> bool:
        """Delete a resume. If it was the default, another resume becomes default."""
        resume = self.get_by_id(resume_id, user_id)
        if not resume:
            return False

        was_default = resume.is_default
        self.db.delete(resume)
        self.db.commit()

        # If we deleted the default, promote another resume to default
        if was_default:
            next_resume = (
                self.db.query(Resume)
                .filter(Resume.user_id == user_id)
                .order_by(Resume.created_at.desc())
                .first()
            )
            if next_resume:
                next_resume.is_default = True
                self.db.commit()

        return True

    def get_default(self, user_id: int) -> Resume | None:
        """Get the user's default resume, if any."""
        return (
            self.db.query(Resume)
            .filter(Resume.user_id == user_id, Resume.is_default == True)
            .first()
        )