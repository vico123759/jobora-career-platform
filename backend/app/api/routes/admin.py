"""Admin CMS routes: RBAC-gated management with audit logging."""

from typing import Any
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.models import (
    AcademyCourse,
    AcademyLesson,
    AdminAuditLog,
    Application,
    CareerPath,
    Certificate,
    User,
)
from app.schemas.schemas import (
    AcademyCourseCreate,
    AcademyCourseOut,
    AcademyCourseUpdate,
    AdminAuditLogOut,
    CareerPathCreate,
    CareerPathOut,
)
from app.services.academy.service import AcademyService

router = APIRouter(tags=["Admin"])


def _require_admin(current_user: User) -> None:
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin access required.")


def _log_action(
    db: Session,
    admin_user_id: int,
    action: str,
    target_type: str | None = None,
    target_id: int | None = None,
    details: dict | None = None,
) -> None:
    log = AdminAuditLog(
        admin_user_id=admin_user_id,
        action=action,
        target_type=target_type,
        target_id=target_id,
        details=details,
    )
    db.add(log)
    db.commit()


# -- Admin dashboard --------------------------------------------------------

@router.get("/admin/stats")
def admin_stats(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """High-level admin stats."""
    _require_admin(current_user)
    return {
        "total_users": db.query(User).count(),
        "total_applications": db.query(Application).count(),
        "total_courses": db.query(AcademyCourse).count(),
        "total_certificates": db.query(Certificate).count(),
    }


# -- Admin: Course management ----------------------------------------------

@router.get("/admin/courses", response_model=list[AcademyCourseOut])
def admin_list_courses(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    service = AcademyService(db)
    return service.list_courses()


@router.post("/admin/courses", response_model=AcademyCourseOut, status_code=201)
def admin_create_course(
    payload: AcademyCourseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    service = AcademyService(db)
    course = service.create_course(payload)
    _log_action(db, current_user.id, "create_course", "course", course.id, {"title": course.title})
    return course


@router.patch("/admin/courses/{course_id}", response_model=AcademyCourseOut)
def admin_update_course(
    course_id: int,
    payload: AcademyCourseUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    service = AcademyService(db)
    course = service.update_course(course_id, payload)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    _log_action(db, current_user.id, "update_course", "course", course.id, {"title": course.title})
    return course


@router.delete("/admin/courses/{course_id}", status_code=204)
def admin_delete_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    service = AcademyService(db)
    if not service.delete_course(course_id):
        raise HTTPException(status_code=404, detail="Course not found.")
    _log_action(db, current_user.id, "delete_course", "course", course_id)
    return None


# -- Admin: Career paths ----------------------------------------------------

@router.get("/admin/career-paths", response_model=list[CareerPathOut])
def list_career_paths(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return db.query(CareerPath).order_by(CareerPath.name).all()


@router.post("/admin/career-paths", response_model=CareerPathOut, status_code=201)
def create_career_path(
    payload: CareerPathCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    _require_admin(current_user)
    row = CareerPath(**payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    _log_action(db, current_user.id, "create_career_path", "career_path", row.id, {"name": row.name})
    return row


# -- Admin: Audit log -------------------------------------------------------

@router.get("/admin/audit-log", response_model=list[AdminAuditLogOut])
def list_audit_log(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
    limit: int = Query(50, ge=1, le=500),
):
    _require_admin(current_user)
    return (
        db.query(AdminAuditLog)
        .order_by(AdminAuditLog.created_at.desc())
        .limit(limit)
        .all()
    )