from datetime import date, datetime
from typing import Any
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    marketing_consent: bool = False


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class GoogleAuthIn(BaseModel):
    credential: str | None = None
    id_token: str | None = None
    token: str | None = None

    def resolved_token(self) -> str:
        tok = (self.credential or self.id_token or self.token or "").strip()
        return tok

class VerifyEmailIn(BaseModel):
    email: EmailStr
    code: str = Field(min_length=6, max_length=6)
class ForgotPasswordRequest(BaseModel):
    email: EmailStr

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=128)
class PreferencesIn(BaseModel):
    marketing_consent: bool

class UserOut(BaseModel):
    id: int
    email: EmailStr
    full_name: str
    marketing_consent: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


ALLOWED_STATUSES = {
    "interested", "saved", "applied", "assessment",
    "interviewing", "offer", "rejected", "withdrawn"
}


class ApplicationCreate(BaseModel):
    company_name: str = Field(min_length=1, max_length=200)
    job_title: str = Field(min_length=1, max_length=255)
    status: str = "saved"
    job_url: str | None = None
    platform: str | None = None
    location: str | None = None
    salary_info: str | None = None
    applied_date: date | None = None
    follow_up_date: date | None = None
    interview_date: datetime | None = None
    notes: str | None = None
    eligibility_notes: str | None = None
    # Phase 3 additions
    match_score: float | None = Field(None, ge=0.0, le=1.0)
    recruiter_email: str | None = None
    email_subject: str | None = None
    email_draft: str | None = None
    resume_id: int | None = None


class ApplicationUpdate(BaseModel):
    company_name: str | None = None
    job_title: str | None = None
    status: str | None = None
    job_url: str | None = None
    platform: str | None = None
    location: str | None = None
    salary_info: str | None = None
    applied_date: date | None = None
    follow_up_date: date | None = None
    interview_date: datetime | None = None
    notes: str | None = None
    eligibility_notes: str | None = None
    # Phase 3 additions
    match_score: float | None = Field(None, ge=0.0, le=1.0)
    recruiter_email: str | None = None
    email_subject: str | None = None
    email_draft: str | None = None
    resume_id: int | None = None


class ApplicationOut(ApplicationCreate):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class CompanyCreate(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    website: str | None = None
    location: str | None = None
    industry: str | None = None
    notes: str | None = None


class CompanyOut(CompanyCreate):
    id: int
    created_at: datetime
    model_config = {"from_attributes": True}


class CalendarEventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    event_type: str = "reminder"
    start_time: datetime
    end_time: datetime | None = None
    notes: str | None = None


class CalendarEventOut(CalendarEventCreate):
    id: int
    created_at: datetime
    model_config = {"from_attributes": True}


class AIChatHistoryItem(BaseModel):
    role: str
    text: str = Field(max_length=4000)


class AIChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=12000)
    mode: str = "assistant"
    conversation_id: int | None = None
    history: list[AIChatHistoryItem] = Field(default_factory=list, max_length=12)
    stream: bool = False


class ResearchRequest(BaseModel):
    query: str = Field(min_length=5)
    stream: bool = False


class ImageGenRequest(BaseModel):
    prompt: str = Field(min_length=3, max_length=1000)


class StudyProgressModuleUpdate(BaseModel):
    subject: str
    lesson_slug: str
    completed: bool = True
    quiz_score: float | None = None


class CookieConsentIn(BaseModel):
    essential: bool = True
    analytics: bool = False
    marketing: bool = False


# Resume schemas (Phase 3)
class ResumeCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    source_type: str = Field(pattern=r"^(upload|builder)$")
    parsed_text: str | None = None
    structured_json: dict[str, Any] | None = None
    work_mode_preference: str | None = Field(
        None, pattern=r"^(remote|hybrid|onsite|both|any)$"
    )
    preferred_locations: list[str] | None = None
    is_default: bool = False


class ResumeUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    source_type: str | None = Field(None, pattern=r"^(upload|builder)$")
    parsed_text: str | None = None
    structured_json: dict[str, Any] | None = None
    work_mode_preference: str | None = Field(
        None, pattern=r"^(remote|hybrid|onsite|both|any)$"
    )
    preferred_locations: list[str] | None = None
    is_default: bool | None = None


class ResumeOut(ResumeCreate):
    id: int
    user_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# =====================================================================
# Phase 4 — Matching & Outreach schemas
# =====================================================================

class JobMatchScore(BaseModel):
    job_id: int
    title: str
    company_name: str
    score: float = Field(ge=0.0, le=1.0)
    reason: str
    matched_skills: list[str]
    missing_skills: list[str]
    apply_url: str | None = None
    source_platform: str | None = None
    work_arrangement: str | None = None
    location: str | None = None


class JobMatchRecommendations(BaseModel):
    resume_id: int
    total_jobs_scored: int
    matches: list[JobMatchScore]


class OutreachDraftCreate(BaseModel):
    application_id: int | None = None
    resume_id: int | None = None
    job_id: int | None = None
    recipient_email: str = Field(min_length=1, max_length=255)
    subject: str = Field(min_length=1, max_length=500)
    body: str = Field(min_length=1, max_length=10000)
    match_score: float | None = Field(None, ge=0.0, le=1.0)


class OutreachDraftOut(BaseModel):
    id: int
    user_id: int
    application_id: int | None = None
    resume_id: int | None = None
    job_id: int | None = None
    idempotency_key: str
    status: str
    recipient_email: str
    subject: str
    body: str
    match_score: float | None = None
    sent_at: datetime | None = None
    provider_message_id: str | None = None
    webhook_status: str | None = None
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class OutreachApproveRequest(BaseModel):
    message_id: int


class OutreachSendRequest(BaseModel):
    message_id: int


class OutreachSentOut(BaseModel):
    id: int
    status: str
    recipient_email: str
    subject: str
    sent_at: datetime | None = None
    provider_message_id: str | None = None
    webhook_status: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


class SuppressionCreate(BaseModel):
    email: str = Field(min_length=1, max_length=255)
    reason: str | None = None


class SuppressionOut(BaseModel):
    id: int
    user_id: int
    email: str
    reason: str | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# =====================================================================
# Phase 5 — Academy & Admin schemas
# =====================================================================

class AcademyCourseBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=200)
    description: str | None = None
    stage: int = Field(ge=1, le=8)
    order_index: int = 0
    duration_minutes: int = 0
    is_published: bool = False


class AcademyCourseCreate(AcademyCourseBase):
    pass


class AcademyCourseUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    slug: str | None = Field(None, min_length=1, max_length=200)
    description: str | None = None
    stage: int | None = Field(None, ge=1, le=8)
    order_index: int | None = None
    duration_minutes: int | None = None
    is_published: bool | None = None


class AcademyCourseOut(AcademyCourseBase):
    id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AcademyLessonBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    slug: str = Field(min_length=1, max_length=200)
    content: str | None = None
    quiz_id: int | None = None
    order_index: int = 0
    is_published: bool = False


class AcademyLessonCreate(AcademyLessonBase):
    pass


class AcademyLessonUpdate(BaseModel):
    title: str | None = Field(None, min_length=1, max_length=200)
    slug: str | None = Field(None, min_length=1, max_length=200)
    content: str | None = None
    quiz_id: int | None = None
    order_index: int | None = None
    is_published: bool | None = None


class AcademyLessonOut(AcademyLessonBase):
    id: int
    course_id: int
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


class AcademyQuizBase(BaseModel):
    question: str = Field(min_length=1)
    options: list[str] | None = None
    correct_answer_index: int
    explanation: str | None = None


class AcademyQuizCreate(AcademyQuizBase):
    pass


class AcademyQuizOut(AcademyQuizBase):
    id: int
    lesson_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AcademyAssignmentBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    instructions: str | None = None
    max_points: float = 100.0


class AcademyAssignmentCreate(AcademyAssignmentBase):
    pass


class AcademyAssignmentOut(AcademyAssignmentBase):
    id: int
    lesson_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AcademyExamBase(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    passing_score: float = 70.0
    time_limit_minutes: int | None = None


class AcademyExamCreate(AcademyExamBase):
    pass


class AcademyExamOut(AcademyExamBase):
    id: int
    course_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


class AcademyExamQuestionBase(BaseModel):
    question: str = Field(min_length=1)
    options: list[str] | None = None
    correct_answer_index: int
    explanation: str | None = None
    order_index: int = 0


class AcademyExamQuestionCreate(AcademyExamQuestionBase):
    pass


class AcademyExamQuestionOut(AcademyExamQuestionBase):
    id: int
    exam_id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# Progress tracking
class StudyProgressUpdate(BaseModel):
    course_id: int
    lesson_slug: str
    completed: bool = True
    quiz_score: float | None = Field(None, ge=0.0, le=100.0)


class StudyProgressOut(BaseModel):
    id: int
    user_id: int
    course_id: int
    lesson_slug: str
    completed: bool
    quiz_score: float | None = None
    updated_at: datetime

    model_config = {"from_attributes": True}


# Certificate schemas
class CertificateOut(BaseModel):
    id: int
    user_id: int
    course_id: int
    verification_id: str
    issued_at: datetime
    certificate_url: str | None = None

    model_config = {"from_attributes": True}


class CertificateVerify(BaseModel):
    verification_id: str


class CertificateVerifyOut(BaseModel):
    valid: bool
    course_title: str | None = None
    user_name: str | None = None
    issued_at: datetime | None = None


# Career path schemas
class CareerPathBase(BaseModel):
    name: str = Field(min_length=1, max_length=200)
    description: str | None = None
    stage_order: list[int] | None = None


class CareerPathCreate(CareerPathBase):
    pass


class CareerPathOut(CareerPathBase):
    id: int
    created_at: datetime

    model_config = {"from_attributes": True}


# Admin audit log schemas
class AdminAuditLogOut(BaseModel):
    id: int
    admin_user_id: int
    action: str
    target_type: str | None = None
    target_id: int | None = None
    details: dict[str, Any] | None = None
    created_at: datetime

    model_config = {"from_attributes": True}


# Socratic tutor request/response
class TutorAskRequest(BaseModel):
    question: str = Field(min_length=1, max_length=2000)
    lesson_id: int | None = None
    course_id: int | None = None
    conversation_id: int | None = None
    history: list[AIChatHistoryItem] = Field(default_factory=list, max_length=10)


class TutorAskResponse(BaseModel):
    answer: str
    conversation_id: int
