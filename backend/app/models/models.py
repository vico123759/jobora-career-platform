import sqlalchemy as sa
from datetime import datetime, timezone
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Boolean, ForeignKey, Date, Float, JSON
)
from sqlalchemy.orm import relationship
from app.db.session import Base


def utcnow():
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    full_name = Column(String(150), nullable=False)
    hashed_password = Column(String(255), nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    verification_code = Column(String(6), nullable=True)
    verification_expires_at = Column(DateTime(timezone=True), nullable=True)
    verification_attempts = Column(Integer, default=0, nullable=False)
    reset_code_hash = Column(String(255), nullable=True)
    reset_code_expires_at = Column(DateTime(timezone=True), nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    is_admin = Column(Boolean, default=False, nullable=False)
    marketing_consent = Column(Boolean, default=False, nullable=False)
    failed_login_attempts = Column(Integer, default=0, nullable=False)
    locked_until = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    applications = relationship("Application", back_populates="user", cascade="all, delete-orphan")
    companies = relationship("Company", back_populates="user", cascade="all, delete-orphan")
    documents = relationship("Document", back_populates="user", cascade="all, delete-orphan")
    events = relationship("CalendarEvent", back_populates="user", cascade="all, delete-orphan")
    conversations = relationship("AIConversation", back_populates="user", cascade="all, delete-orphan")
    research_reports = relationship("ResearchReport", back_populates="user", cascade="all, delete-orphan")
    generated_images = relationship("GeneratedImage", back_populates="user", cascade="all, delete-orphan")
    resumes = relationship("Resume", back_populates="user", cascade="all, delete-orphan")


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    name = Column(String(200), nullable=False, index=True)
    website = Column(String(500), nullable=True)
    location = Column(String(200), nullable=True)
    industry = Column(String(150), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="companies")
    applications = relationship("Application", back_populates="company")


class JobOpportunity(Base):
    __tablename__ = "job_opportunities"

    id = Column(Integer, primary_key=True, index=True)
    source_slug = Column(String(40), nullable=True, index=True)  # arbeitnow, jobicy, remoteok, manual
    external_id = Column(String(255), nullable=True, index=True)
    dedupe_key = Column(String(64), nullable=True, unique=True, index=True)
    title = Column(String(255), nullable=False, index=True)
    company_name = Column(String(200), nullable=False, index=True)
    location = Column(String(200), nullable=True)
    work_arrangement = Column(String(50), nullable=True)  # remote, hybrid, onsite
    employment_type = Column(String(50), nullable=True)   # full-time, internship, contract
    experience_level = Column(String(50), nullable=True)  # entry, junior, graduate, trainee
    salary_info = Column(String(120), nullable=True)
    source_platform = Column(String(120), nullable=False)
    apply_url = Column(String(1000), nullable=False, unique=True)
    attribution_text = Column(String(255), nullable=True)
    attribution_url = Column(String(500), nullable=True)
    description = Column(Text, nullable=True)
    posted_date = Column(Date, nullable=True)
    eligibility_notes = Column(Text, nullable=True)
    skills = Column(JSON, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    fetched_at = Column(DateTime(timezone=True), nullable=True, index=True)
    expires_at = Column(DateTime(timezone=True), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class ApplicationHistory(Base):
    __tablename__ = "application_history"

    id = Column(Integer, primary_key=True, index=True)
    application_id = Column(Integer, ForeignKey("applications.id", ondelete="CASCADE"), nullable=False, index=True)
    old_status = Column(String(40), nullable=True)
    new_status = Column(String(40), nullable=False)
    changed_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    application = relationship("Application", back_populates="history")


class Document(Base):
    __tablename__ = "documents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    content_type = Column(String(120), nullable=False)
    storage_path = Column(String(1000), nullable=False)
    file_size = Column(Integer, nullable=False)
    category = Column(String(60), default="cv", nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="documents")


class CalendarEvent(Base):
    __tablename__ = "calendar_events"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    event_type = Column(String(50), default="reminder", nullable=False)  # interview, deadline, follow_up, study
    start_time = Column(DateTime(timezone=True), nullable=False)
    end_time = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="events")


class AIConversation(Base):
    __tablename__ = "ai_conversations"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), default="New Conversation", nullable=False)
    mode = Column(String(50), default="assistant", nullable=False)  # assistant, scout, prep, interview, insights
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="conversations")
    messages = relationship("AIMessage", back_populates="conversation", cascade="all, delete-orphan")


class AIMessage(Base):
    __tablename__ = "ai_messages"

    id = Column(Integer, primary_key=True, index=True)
    conversation_id = Column(Integer, ForeignKey("ai_conversations.id", ondelete="CASCADE"), nullable=False, index=True)
    role = Column(String(20), nullable=False)  # user, assistant
    content = Column(Text, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    conversation = relationship("AIConversation", back_populates="messages")


class ResearchReport(Base):
    __tablename__ = "research_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    query = Column(Text, nullable=False)
    status = Column(String(30), default="completed", nullable=False)
    summary = Column(Text, nullable=True)
    findings = Column(JSON, nullable=True)
    sources = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="research_reports")


class GeneratedImage(Base):
    __tablename__ = "generated_images"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    prompt = Column(Text, nullable=False)
    image_url = Column(String(1000), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    user = relationship("User", back_populates="generated_images")


class StudyProgress(Base):
    __tablename__ = "study_progress"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    subject = Column(String(100), nullable=False, index=True)
    lesson_slug = Column(String(150), nullable=False)
    completed = Column(Boolean, default=False, nullable=False)
    quiz_score = Column(Float, nullable=True)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


class Resume(Base):
    """Parsed resume stored in-memory (never raw file on disk)."""

    __tablename__ = "resumes"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    source_type = Column(String(20), nullable=False)  # upload | builder
    parsed_text = Column(Text, nullable=True)  # raw extracted text
    structured_json = Column(JSON, nullable=True)  # structured parsed fields
    work_mode_preference = Column(String(20), nullable=True)  # remote | hybrid | onsite | both | any
    preferred_locations = Column(JSON, nullable=True)  # list[str]
    is_default = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="resumes")
    applications = relationship("Application", back_populates="resume")


class Application(Base):
    __tablename__ = "applications"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    company_id = Column(Integer, ForeignKey("companies.id", ondelete="SET NULL"), nullable=True)
    company_name = Column(String(200), nullable=False, index=True)
    job_title = Column(String(255), nullable=False, index=True)
    status = Column(String(40), default="saved", nullable=False, index=True)
    job_url = Column(String(1000), nullable=True)
    platform = Column(String(120), nullable=True)
    location = Column(String(200), nullable=True)
    salary_info = Column(String(120), nullable=True)
    applied_date = Column(Date, nullable=True)
    follow_up_date = Column(Date, nullable=True)
    interview_date = Column(DateTime(timezone=True), nullable=True)
    notes = Column(Text, nullable=True)
    eligibility_notes = Column(Text, nullable=True)
    # Phase 3 additions
    match_score = Column(Float, nullable=True)  # 0.0-1.0 fit score from AI
    recruiter_email = Column(String(255), nullable=True)
    email_subject = Column(String(500), nullable=True)
    email_draft = Column(Text, nullable=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User", back_populates="applications")
    company = relationship("Company", back_populates="applications")
    history = relationship("ApplicationHistory", back_populates="application", cascade="all, delete-orphan")
    resume = relationship("Resume", back_populates="applications")


class CookieConsent(Base):
    __tablename__ = "cookie_consents"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True, index=True)
    essential = Column(Boolean, default=True, nullable=False)
    analytics = Column(Boolean, default=False, nullable=False)
    marketing = Column(Boolean, default=False, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)


# =====================================================================
# Phase 5 — Academy & Admin Models
# =====================================================================

class AcademyCourse(Base):
    """Academy course definition."""

    __tablename__ = "academy_courses"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String(200), nullable=False, index=True)
    slug = Column(String(200), nullable=False, unique=True, index=True)
    description = Column(Text, nullable=True)
    stage = Column(Integer, nullable=False, index=True)  # 1-8
    order_index = Column(Integer, default=0, nullable=False)
    duration_minutes = Column(Integer, default=0, nullable=False)
    is_published = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    lessons = relationship("AcademyLesson", back_populates="course", cascade="all, delete-orphan")


class AcademyLesson(Base):
    """Academy lesson within a course."""

    __tablename__ = "academy_lessons"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("academy_courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    slug = Column(String(200), nullable=False)
    content = Column(Text, nullable=True)  # lesson content (markdown/html)
    quiz_id = Column(Integer, ForeignKey("academy_quizzes.id", ondelete="SET NULL"), nullable=True, index=True)
    order_index = Column(Integer, default=0, nullable=False)
    is_published = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    course = relationship("AcademyCourse", back_populates="lessons")
    quiz = relationship("AcademyQuiz", foreign_keys=[quiz_id], uselist=False)


class AcademyQuiz(Base):
    """Quiz questions for a lesson."""

    __tablename__ = "academy_quizzes"

    id = Column(Integer, primary_key=True, index=True)
    lesson_id = Column(Integer, ForeignKey("academy_lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=True)  # list of option strings
    correct_answer_index = Column(Integer, nullable=False)  # index into options
    explanation = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    lesson = relationship("AcademyLesson", foreign_keys=[lesson_id])


class AcademyAssignment(Base):
    """Assignment within a lesson."""

    __tablename__ = "academy_assignments"

    id = Column(Integer, primary_key=True, index=True)
    lesson_id = Column(Integer, ForeignKey("academy_lessons.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    instructions = Column(Text, nullable=True)
    max_points = Column(Float, default=100.0, nullable=False)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AcademyExam(Base):
    """Exam within a course."""

    __tablename__ = "academy_exams"

    id = Column(Integer, primary_key=True, index=True)
    course_id = Column(Integer, ForeignKey("academy_courses.id", ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(200), nullable=False)
    passing_score = Column(Float, default=70.0, nullable=False)  # percentage 0-100
    time_limit_minutes = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AcademyExamQuestion(Base):
    """Question within an exam."""

    __tablename__ = "academy_exam_questions"

    id = Column(Integer, primary_key=True, index=True)
    exam_id = Column(Integer, ForeignKey("academy_exams.id", ondelete="CASCADE"), nullable=False, index=True)
    question = Column(Text, nullable=False)
    options = Column(JSON, nullable=True)
    correct_answer_index = Column(Integer, nullable=False)
    explanation = Column(Text, nullable=True)
    order_index = Column(Integer, default=0, nullable=False)


class Certificate(Base):
    """Certificate issued upon course completion."""

    __tablename__ = "certificates"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id = Column(Integer, ForeignKey("academy_courses.id", ondelete="CASCADE"), nullable=False, index=True)
    verification_id = Column(String(64), nullable=False, unique=True, index=True)  # public verification ID
    issued_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    certificate_url = Column(String(500), nullable=True)

    user = relationship("User")
    course = relationship("AcademyCourse")


class CareerPath(Base):
    """Career path definition mapping stages to courses."""

    __tablename__ = "career_paths"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    description = Column(Text, nullable=True)
    stage_order = Column(JSON, nullable=True)  # list of stage numbers in order
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)


class AdminAuditLog(Base):
    """Immutable audit log for admin actions."""

    __tablename__ = "admin_audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    admin_user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    action = Column(String(100), nullable=False, index=True)
    target_type = Column(String(50), nullable=True)  # user, course, lesson, etc.
    target_id = Column(Integer, nullable=True, index=True)
    details = Column(JSON, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    admin_user = relationship("User")


class EmailSuppression(Base):
    """Email suppression list — addresses that must never receive outreach."""

    __tablename__ = "email_suppressions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    email = Column(String(255), nullable=False, index=True)
    reason = Column(String(255), nullable=True)  # unsubscribe, bounce, spam, manual
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)

    __table_args__ = (
        sa.UniqueConstraint("user_id", "email", name="uq_user_email_suppression"),
    )

    user = relationship("User")


class OutreachMessage(Base):
    """Outreach message draft/sent record with idempotency and status tracking.

    Status lifecycle: draft -> approved -> sent/failed/suppressed
    """

    __tablename__ = "outreach_messages"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    application_id = Column(Integer, ForeignKey("applications.id", ondelete="CASCADE"), nullable=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id", ondelete="SET NULL"), nullable=True, index=True)
    job_id = Column(Integer, ForeignKey("job_opportunities.id", ondelete="SET NULL"), nullable=True, index=True)
    idempotency_key = Column(String(64), nullable=False, unique=True, index=True)
    status = Column(String(20), nullable=False, index=True)  # draft, approved, sent, failed, suppressed
    recipient_email = Column(String(255), nullable=False, index=True)
    subject = Column(String(500), nullable=False)
    body = Column(Text, nullable=False)
    match_score = Column(Float, nullable=True)  # 0.0-1.0 fit score at time of draft
    sent_at = Column(DateTime(timezone=True), nullable=True)
    provider_message_id = Column(String(255), nullable=True)
    webhook_status = Column(String(50), nullable=True)
    created_at = Column(DateTime(timezone=True), default=utcnow, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utcnow, onupdate=utcnow, nullable=False)

    user = relationship("User")
    application = relationship("Application")
    resume = relationship("Resume")
    job = relationship("JobOpportunity")
