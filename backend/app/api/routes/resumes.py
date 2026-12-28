"""Resume routes: upload, builder, CRUD, default toggle."""

import os
from typing import Any
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.models.models import Resume
from app.schemas.schemas import (
    ResumeCreate,
    ResumeUpdate,
    ResumeOut,
)
from app.api.deps import get_current_user
from app.services.resumes.service import ResumeService

router = APIRouter(prefix="/resumes", tags=["Resumes"])

MAX_RESUME_FILE_SIZE = 10 * 1024 * 1024  # 10 MB
ALLOWED_RESUME_EXTENSIONS = {".pdf", ".docx"}


@router.post("", response_model=ResumeOut, status_code=201)
def create_resume_upload(
    title: str = Form(...),
    source_type: str = Form(...),
    file: UploadFile = File(...),
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Upload and parse a resume file (PDF/DOCX) entirely in memory."""
    if source_type not in ("upload", "builder"):
        raise HTTPException(status_code=400, detail="source_type must be 'upload' or 'builder'")
    if source_type != "upload":
        raise HTTPException(status_code=400, detail="Use builder endpoint for non-file resumes")

    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided.")

    ext = os.path.splitext(file.filename)[1].lower()
    if ext not in ALLOWED_RESUME_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file type '{ext}'. Only PDF and DOCX are allowed.",
        )

    file_bytes = file.file.read()
    if len(file_bytes) > MAX_RESUME_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail=f"File too large. Maximum size is {MAX_RESUME_FILE_SIZE // (1024 * 1024)} MB.",
        )
    if len(file_bytes) == 0:
        raise HTTPException(status_code=400, detail="Empty file uploaded.")

    service = ResumeService(db)
    try:
        resume = service.create_from_upload(
            user_id=current_user.id,
            title=title,
            file_bytes=file_bytes,
            filename=file.filename or "resume.pdf",
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    return resume


@router.post("/builder", response_model=ResumeOut, status_code=201)
def create_resume_builder(
    payload: ResumeCreate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create a resume from builder input (no file)."""
    if payload.source_type != "builder":
        raise HTTPException(status_code=400, detail="source_type must be 'builder'")
    service = ResumeService(db)
    resume = service.create_from_builder(
        user_id=current_user.id,
        title=payload.title,
        parsed_text=payload.parsed_text,
        structured_json=payload.structured_json,
        work_mode_preference=payload.work_mode_preference,
        preferred_locations=payload.preferred_locations,
        is_default=payload.is_default,
    )
    return resume


@router.get("", response_model=list[ResumeOut])
def list_resumes(
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List all resumes for the current user."""
    service = ResumeService(db)
    return service.list_for_user(user_id=current_user.id)


@router.get("/{resume_id}", response_model=ResumeOut)
def get_resume(
    resume_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Get a specific resume by ID."""
    service = ResumeService(db)
    resume = service.get_by_id(resume_id=resume_id, user_id=current_user.id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


@router.patch("/{resume_id}", response_model=ResumeOut)
def update_resume(
    resume_id: int,
    payload: ResumeUpdate,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Update a resume's fields."""
    service = ResumeService(db)
    resume = service.update(resume_id=resume_id, user_id=current_user.id, payload=payload)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


@router.post("/{resume_id}/set-default", response_model=ResumeOut)
def set_default_resume(
    resume_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Set a resume as the user's default."""
    service = ResumeService(db)
    resume = service.set_default(resume_id=resume_id, user_id=current_user.id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return resume


@router.delete("/{resume_id}", status_code=204)
def delete_resume(
    resume_id: int,
    current_user = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Delete a resume."""
    service = ResumeService(db)
    success = service.delete(resume_id=resume_id, user_id=current_user.id)
    if not success:
        raise HTTPException(status_code=404, detail="Resume not found.")
    return None