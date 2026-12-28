"""Academy service: course/lesson/quiz/exam management and progress tracking."""

from datetime import datetime, timezone
from typing import Any
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import settings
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
    AcademyCourseUpdate,
    AcademyExamCreate,
    AcademyExamQuestionCreate,
    AcademyLessonCreate,
    AcademyLessonUpdate,
    AcademyQuizCreate,
    StudyProgressUpdate,
)


class AcademyService:
    """Service layer for academy course/lesson/quiz/exam management."""

    def __init__(self, db: Session):
        self.db = db

    # -- Course CRUD -------------------------------------------------------
    def list_courses(self) -> list[AcademyCourse]:
        return (
            self.db.query(AcademyCourse)
            .order_by(AcademyCourse.stage, AcademyCourse.order_index)
            .all()
        )

    def get_course(self, course_id: int) -> AcademyCourse | None:
        return self.db.query(AcademyCourse).filter(AcademyCourse.id == course_id).first()

    def create_course(self, payload: AcademyCourseCreate) -> AcademyCourse:
        course = AcademyCourse(**payload.model_dump())
        self.db.add(course)
        self.db.commit()
        self.db.refresh(course)
        return course

    def update_course(self, course_id: int, payload: AcademyCourseUpdate) -> AcademyCourse | None:
        course = self.get_course(course_id)
        if not course:
            return None
        data = payload.model_dump(exclude_unset=True)
        for k, v in data.items():
            setattr(course, k, v)
        course.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(course)
        return course

    def delete_course(self, course_id: int) -> bool:
        course = self.get_course(course_id)
        if not course:
            return False
        self.db.delete(course)
        self.db.commit()
        return True

    # -- Lesson CRUD -------------------------------------------------------
    def list_lessons(self, course_id: int) -> list[AcademyLesson]:
        return (
            self.db.query(AcademyLesson)
            .filter(AcademyLesson.course_id == course_id)
            .order_by(AcademyLesson.order_index)
            .all()
        )

    def get_lesson(self, lesson_id: int) -> AcademyLesson | None:
        return self.db.query(AcademyLesson).filter(AcademyLesson.id == lesson_id).first()

    def create_lesson(self, payload: AcademyLessonCreate) -> AcademyLesson:
        lesson = AcademyLesson(**payload.model_dump())
        self.db.add(lesson)
        self.db.commit()
        self.db.refresh(lesson)
        return lesson

    def update_lesson(self, lesson_id: int, payload: AcademyLessonUpdate) -> AcademyLesson | None:
        lesson = self.get_lesson(lesson_id)
        if not lesson:
            return None
        data = payload.model_dump(exclude_unset=True)
        for k, v in data.items():
            setattr(lesson, k, v)
        lesson.updated_at = datetime.now(timezone.utc)
        self.db.commit()
        self.db.refresh(lesson)
        return lesson

    def delete_lesson(self, lesson_id: int) -> bool:
        lesson = self.get_lesson(lesson_id)
        if not lesson:
            return False
        self.db.delete(lesson)
        self.db.commit()
        return True

    # -- Quiz CRUD ---------------------------------------------------------
    def get_quiz(self, quiz_id: int) -> AcademyQuiz | None:
        return self.db.query(AcademyQuiz).filter(AcademyQuiz.id == quiz_id).first()

    def create_quiz(self, payload: AcademyQuizCreate) -> AcademyQuiz:
        quiz = AcademyQuiz(**payload.model_dump())
        self.db.add(quiz)
        self.db.commit()
        self.db.refresh(quiz)
        return quiz

    # -- Exam CRUD ---------------------------------------------------------
    def get_exam(self, exam_id: int) -> AcademyExam | None:
        return self.db.query(AcademyExam).filter(AcademyExam.id == exam_id).first()

    def create_exam(self, payload: AcademyExamCreate) -> AcademyExam:
        exam = AcademyExam(**payload.model_dump())
        self.db.add(exam)
        self.db.commit()
        self.db.refresh(exam)
        return exam

    def create_exam_question(self, payload: AcademyExamQuestionCreate) -> AcademyExamQuestion:
        exam_question = AcademyExamQuestion(**payload.model_dump())
        self.db.add(exam_question)
        self.db.commit()
        self.db.refresh(exam_question)
        return exam_question

    # -- Progress tracking ------------------------------------------------
    def get_progress(
        self, user_id: int, course_id: int
    ) -> list[StudyProgress]:
        return (
            self.db.query(StudyProgress)
            .filter(
                StudyProgress.user_id == user_id,
                StudyProgress.subject == f"course:{course_id}",
            )
            .all()
        )

    def update_progress(
        self,
        user_id: int,
        payload: StudyProgressUpdate,
    ) -> StudyProgress:
        row = (
            self.db.query(StudyProgress)
            .filter(
                StudyProgress.user_id == user_id,
                StudyProgress.subject == f"course:{payload.course_id}",
                StudyProgress.lesson_slug == payload.lesson_slug,
            )
            .first()
        )
        if row:
            row.completed = payload.completed
            row.quiz_score = payload.quiz_score
            row.updated_at = datetime.now(timezone.utc)
        else:
            row = StudyProgress(
                user_id=user_id,
                subject=f"course:{payload.course_id}",
                lesson_slug=payload.lesson_slug,
                completed=payload.completed,
                quiz_score=payload.quiz_score,
            )
            self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    # -- Certificate -------------------------------------------------------
    def issue_certificate(
        self,
        user_id: int,
        course_id: int,
    ) -> Certificate:
        # Check if already issued
        existing = (
            self.db.query(Certificate)
            .filter(
                Certificate.user_id == user_id,
                Certificate.course_id == course_id,
            )
            .first()
        )
        if existing:
            return existing

        verification_id = f"JORA-{uuid4().hex[:12].upper()}"
        cert = Certificate(
            user_id=user_id,
            course_id=course_id,
            verification_id=verification_id,
        )
        self.db.add(cert)
        self.db.commit()
        self.db.refresh(cert)
        return cert

    def get_certificate_by_verification(
        self,
        verification_id: str,
    ) -> Certificate | None:
        return (
            self.db.query(Certificate)
            .filter(Certificate.verification_id == verification_id)
            .first()
        )