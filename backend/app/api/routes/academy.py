"""Academy routes: courses, lessons, quizzes, exams, certificates."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.models import (
    AcademyCourse,
    AcademyExam,
    AcademyExamQuestion,
    AcademyLesson,
    AcademyQuiz,
    Certificate,
    StudyProgress,
    User,
)
from app.schemas.schemas import (
    AcademyCourseCreate,
    AcademyCourseOut,
    AcademyCourseUpdate,
    AcademyExamCreate,
    AcademyExamQuestionCreate,
    AcademyExamOut,
    AcademyLessonCreate,
    AcademyLessonOut,
    AcademyLessonUpdate,
    AcademyQuizCreate,
    AcademyQuizOut,
    CertificateOut,
    StudyProgressOut,
    StudyProgressUpdate,
)
from app.services.academy.service import AcademyService

router = APIRouter(tags=["Academy"])


# -- Course CRUD -----------------------------------------------------------

@router.get("/academy/courses", response_model=list[AcademyCourseOut])
def list_courses(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    service = AcademyService(db)
    return service.list_courses()


@router.post("/academy/courses", response_model=AcademyCourseOut, status_code=201)
def create_course(
    payload: AcademyCourseCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    return service.create_course(payload)


@router.get("/academy/courses/{course_id}", response_model=AcademyCourseOut)
def get_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    course = service.get_course(course_id)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    return course


@router.patch("/academy/courses/{course_id}", response_model=AcademyCourseOut)
def update_course(
    course_id: int,
    payload: AcademyCourseUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    course = service.update_course(course_id, payload)
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    return course


@router.delete("/academy/courses/{course_id}", status_code=204)
def delete_course(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    if not service.delete_course(course_id):
        raise HTTPException(status_code=404, detail="Course not found.")
    return None


# -- Lesson CRUD -----------------------------------------------------------

@router.get("/academy/courses/{course_id}/lessons", response_model=list[AcademyLessonOut])
def list_lessons(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    return service.list_lessons(course_id)


@router.get("/academy/lessons/{lesson_id}", response_model=AcademyLessonOut)
def get_lesson(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    lesson = service.get_lesson(lesson_id)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return lesson


@router.post("/academy/lessons", response_model=AcademyLessonOut, status_code=201)
def create_lesson(
    payload: AcademyLessonCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    return service.create_lesson(payload)


@router.patch("/academy/lessons/{lesson_id}", response_model=AcademyLessonOut)
def update_lesson(
    lesson_id: int,
    payload: AcademyLessonUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    lesson = service.update_lesson(lesson_id, payload)
    if not lesson:
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return lesson


@router.delete("/academy/lessons/{lesson_id}", status_code=204)
def delete_lesson(
    lesson_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    if not service.delete_lesson(lesson_id):
        raise HTTPException(status_code=404, detail="Lesson not found.")
    return None


# -- Quiz CRUD -------------------------------------------------------------

@router.get("/academy/quizzes/{quiz_id}", response_model=AcademyQuizOut)
def get_quiz(
    quiz_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    quiz = service.get_quiz(quiz_id)
    if not quiz:
        raise HTTPException(status_code=404, detail="Quiz not found.")
    return quiz


@router.post("/academy/quizzes", response_model=AcademyQuizOut, status_code=201)
def create_quiz(
    payload: AcademyQuizCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    return service.create_quiz(payload)


# -- Exam CRUD -------------------------------------------------------------

@router.get("/academy/exams/{exam_id}", response_model=AcademyExamOut)
def get_exam(
    exam_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    exam = service.get_exam(exam_id)
    if not exam:
        raise HTTPException(status_code=404, detail="Exam not found.")
    return exam


@router.post("/academy/exams", response_model=AcademyExamOut, status_code=201)
def create_exam(
    payload: AcademyExamCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    return service.create_exam(payload)


@router.post("/academy/exam-questions", response_model=AcademyExamQuestionCreate, status_code=201)
def create_exam_question(
    payload: AcademyExamQuestionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not current_user.is_admin:
        raise HTTPException(status_code=403, detail="Admin only.")
    service = AcademyService(db)
    return service.create_exam_question(payload)


# -- Progress tracking -----------------------------------------------------

@router.get("/academy/progress", response_model=list[StudyProgressOut])
def list_progress(
    course_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    return service.get_progress(user_id=current_user.id, course_id=course_id)


@router.post("/academy/progress", response_model=StudyProgressOut)
def update_progress(
    payload: StudyProgressUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    return service.update_progress(user_id=current_user.id, payload=payload)


# -- Certificate -----------------------------------------------------------

@router.get("/academy/certificates", response_model=list[CertificateOut])
def list_certificates(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    return (
        db.query(Certificate)
        .filter(Certificate.user_id == current_user.id)
        .order_by(Certificate.issued_at.desc())
        .all()
    )


@router.get("/academy/certificates/verify/{verification_id}", response_model=dict)
def verify_certificate(
    verification_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AcademyService(db)
    cert = service.get_certificate_by_verification(verification_id)
    if not cert:
        raise HTTPException(status_code=404, detail="Certificate not found.")
    return {
        "valid": True,
        "course_title": cert.course.title if cert.course else None,
        "user_name": cert.user.full_name if cert.user else None,
        "issued_at": cert.issued_at,
    }