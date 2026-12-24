from datetime import date, datetime
from pydantic import BaseModel, EmailStr, Field


class UserRegister(BaseModel):
    email: EmailStr
    full_name: str = Field(min_length=2, max_length=150)
    password: str = Field(min_length=8, max_length=128)
    marketing_consent: bool = False


class UserLogin(BaseModel):
    email: EmailStr
    password: str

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


class StudyProgressUpdate(BaseModel):
    subject: str
    lesson_slug: str
    completed: bool = True
    quiz_score: float | None = None


class CookieConsentIn(BaseModel):
    essential: bool = True
    analytics: bool = False
    marketing: bool = False
