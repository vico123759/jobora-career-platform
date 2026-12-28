import csv
import io
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.models.models import Application, ApplicationHistory, User
from app.schemas.schemas import (
    ApplicationCreate,
    ApplicationUpdate,
    ApplicationOut,
    ALLOWED_STATUSES,
)
from app.models.models import Application, ApplicationHistory, User, Resume
from app.api.deps import get_current_user

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.get("", response_model=list[ApplicationOut])
def list_applications(
    status: str | None = Query(default=None),
    q: str | None = Query(default=None),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(Application).filter(Application.user_id == current_user.id)
    if status:
        query = query.filter(Application.status == status.lower())
    if q:
        like = f"%{q.strip()}%"
        query = query.filter((Application.company_name.ilike(like)) | (Application.job_title.ilike(like)))
    return query.order_by(Application.updated_at.desc()).all()


@router.post("", response_model=ApplicationOut, status_code=201)
def create_application(
    payload: ApplicationCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    st = payload.status.lower()
    if st not in ALLOWED_STATUSES:
        raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {sorted(ALLOWED_STATUSES)}")

    # Validate resume_id belongs to current user if provided
    if payload.resume_id is not None:
        resume = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=400, detail="Resume not found or not owned by user.")

    data = {**payload.model_dump(), "status": st}
    app_row = Application(user_id=current_user.id, **data)
    db.add(app_row)
    db.flush()
    db.add(ApplicationHistory(application_id=app_row.id, old_status=None, new_status=st))
    db.commit()
    db.refresh(app_row)
    return app_row


@router.patch("/{application_id}", response_model=ApplicationOut)
def update_application(
    application_id: int,
    payload: ApplicationUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = db.query(Application).filter(
        Application.id == application_id, Application.user_id == current_user.id
    ).first()
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")
    data = payload.model_dump(exclude_unset=True)
    if "status" in data:
        new_status = data["status"].lower()
        if new_status not in ALLOWED_STATUSES:
            raise HTTPException(status_code=400, detail=f"Invalid status. Allowed: {sorted(ALLOWED_STATUSES)}")
        if new_status != app_row.status:
            db.add(ApplicationHistory(application_id=app_row.id, old_status=app_row.status, new_status=new_status))
        data["status"] = new_status
    for k, v in data.items():
        setattr(app_row, k, v)
    db.commit()
    db.refresh(app_row)
    return app_row


@router.delete("/{application_id}", status_code=204)
def delete_application(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = db.query(Application).filter(
        Application.id == application_id, Application.user_id == current_user.id
    ).first()
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")
    db.delete(app_row)
    db.commit()


@router.get("/export/csv")
def export_csv(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Application).filter(Application.user_id == current_user.id).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(["ID", "Company", "Job Title", "Status", "Platform", "Location", "Salary", "Applied Date", "Job URL"])
    for r in rows:
        writer.writerow([r.id, r.company_name, r.job_title, r.status, r.platform or "", r.location or "", r.salary_info or "", r.applied_date or "", r.job_url or ""])
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=jobora_applications.csv"},
    )


@router.get("/{application_id}/history")
def get_application_history(
    application_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = db.query(Application).filter(
        Application.id == application_id, Application.user_id == current_user.id
    ).first()
    if not app_row:
        raise HTTPException(status_code=404, detail="Application not found.")
    rows = (
        db.query(ApplicationHistory)
        .filter(ApplicationHistory.application_id == application_id)
        .order_by(ApplicationHistory.changed_at.desc())
        .all()
    )
    return [
        {"id": r.id, "old_status": r.old_status, "new_status": r.new_status, "changed_at": r.changed_at.isoformat()}
        for r in rows
    ]
