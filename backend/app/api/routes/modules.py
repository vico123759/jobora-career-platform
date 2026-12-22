import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from app.db.session import get_db
from app.core.config import settings
from app.models.models import (
    User, JobOpportunity, Company, CalendarEvent, Application,
    StudyProgress, ResearchReport, GeneratedImage, CookieConsent
)
from app.schemas.schemas import (
    CompanyCreate, CompanyOut, CalendarEventCreate, CalendarEventOut,
    AIChatRequest, ResearchRequest, ImageGenRequest, StudyProgressUpdate, CookieConsentIn
)
from app.api.deps import get_current_user

router = APIRouter(tags=["Core Modules"])
ARBEITNOW_URL = "https://www.arbeitnow.com/api/job-board-api"

@router.get("/jobs")
def search_jobs(
    q: str | None = Query(default=None),
    location: str | None = Query(default=None),
    work_arrangement: str | None = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(JobOpportunity).filter(JobOpportunity.is_active == True)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter((JobOpportunity.title.ilike(like)) | (JobOpportunity.company_name.ilike(like)))
    if location:
        query = query.filter(JobOpportunity.location.ilike(f"%{location.strip()}%"))
    if work_arrangement:
        query = query.filter(JobOpportunity.work_arrangement == work_arrangement.lower())
    results = query.order_by(JobOpportunity.created_at.desc()).limit(50).all()
    return {
        "results": [
            {
                "id": r.id,
                "title": r.title,
                "company_name": r.company_name,
                "location": r.location,
                "work_arrangement": r.work_arrangement,
                "salary_info": r.salary_info,
                "source_platform": r.source_platform,
                "apply_url": r.apply_url,
                "posted_date": r.posted_date.isoformat() if r.posted_date else None,
                "eligibility_notes": r.eligibility_notes,
            }
            for r in results
        ],
        "notice": None if results else "No verified vacancies match your filter yet. Connect a licensed job-source API in modules.py to pull live listings.",
    }


@router.get("/companies", response_model=list[CompanyOut])
def list_companies(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(Company).filter(Company.user_id == current_user.id).order_by(Company.name.asc()).all()


@router.post("/companies", response_model=CompanyOut, status_code=201)
def create_company(payload: CompanyCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = Company(user_id=current_user.id, **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/companies/{company_id}", status_code=204)
def delete_company(company_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(Company).filter(Company.id == company_id, Company.user_id == current_user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Company not found.")
    db.delete(row)
    db.commit()


@router.get("/calendar", response_model=list[CalendarEventOut])
def list_events(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return db.query(CalendarEvent).filter(CalendarEvent.user_id == current_user.id).order_by(CalendarEvent.start_time.asc()).all()


@router.post("/calendar", response_model=CalendarEventOut, status_code=201)
def create_event(payload: CalendarEventCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = CalendarEvent(user_id=current_user.id, **payload.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.delete("/calendar/{event_id}", status_code=204)
def delete_event(event_id: int, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(CalendarEvent).filter(CalendarEvent.id == event_id, CalendarEvent.user_id == current_user.id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Event not found.")
    db.delete(row)
    db.commit()


@router.get("/search")
def unified_search(q: str = Query(min_length=1), current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    like = f"%{q.strip()}%"
    apps = db.query(Application).filter(
        Application.user_id == current_user.id,
        (Application.company_name.ilike(like)) | (Application.job_title.ilike(like)),
    ).limit(10).all()
    companies = db.query(Company).filter(Company.user_id == current_user.id, Company.name.ilike(like)).limit(10).all()
    reports = db.query(ResearchReport).filter(ResearchReport.user_id == current_user.id, ResearchReport.query.ilike(like)).limit(10).all()
    return {
        "query": q,
        "applications": [{"id": a.id, "title": f"{a.job_title} at {a.company_name}", "status": a.status} for a in apps],
        "companies": [{"id": c.id, "name": c.name} for c in companies],
        "research": [{"id": r.id, "query": r.query, "status": r.status} for r in reports],
    }


@router.get("/study/progress")
def get_study_progress(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(StudyProgress).filter(StudyProgress.user_id == current_user.id).all()
    return [{"subject": r.subject, "lesson_slug": r.lesson_slug, "completed": r.completed, "quiz_score": r.quiz_score} for r in rows]


@router.post("/study/progress")
def update_study_progress(payload: StudyProgressUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    row = db.query(StudyProgress).filter(
        StudyProgress.user_id == current_user.id,
        StudyProgress.subject == payload.subject,
        StudyProgress.lesson_slug == payload.lesson_slug,
    ).first()
    if row:
        row.completed = payload.completed
        row.quiz_score = payload.quiz_score
    else:
        row = StudyProgress(user_id=current_user.id, **payload.model_dump())
        db.add(row)
    db.commit()
    return {"status": "saved", "subject": payload.subject, "lesson_slug": payload.lesson_slug}


@router.post("/ai/chat")
async def jobora_ai_chat(payload: AIChatRequest, current_user: User = Depends(get_current_user)):
    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Jobora AI requires OPENAI_API_KEY in backend/.env. No simulated response was returned.",
        )
    async with httpx.AsyncClient(timeout=120.0) as client:
        resp = await client.post(
            "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": settings.OPENAI_MODEL,
                "max_tokens": 2000,
                "messages": [
                    {"role": "system", "content": "You are Jobora AI. Answer the user's question directly, clearly, and concisely. Do not score, grade, or critique the user unless they explicitly ask you to evaluate an answer."},
                    {"role": "user", "content": payload.message},
                ],
            },
        )
    if resp.status_code != 200:
     raise HTTPException(status_code=502, detail=f"Gemini {resp.status_code}: {resp.text}")
        
    data = resp.json()
    msg = data["choices"][0]["message"]
    return {"reply": msg.get("content") or "No response text returned.", "mode": payload.mode}


@router.get("/research")
def list_research(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(ResearchReport).filter(ResearchReport.user_id == current_user.id).order_by(ResearchReport.created_at.desc()).all()
    return [{"id": r.id, "query": r.query, "status": r.status, "summary": r.summary, "sources": r.sources or [], "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/research", status_code=201)
async def run_deep_research(payload: ResearchRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Deep Research requires OPENAI_API_KEY configured in backend/.env.",
        )
    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(
            "https://generativelanguage.googleapis.com/v1beta/openai/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={
                "model": settings.OPENAI_MODEL,
                "messages": [
                    {"role": "system", "content": "Produce a structured career/company research brief with Executive Summary, Key Findings, Risks/Opportunities, and clearly note any unverified facts. Do NOT invent URLs or citations."},
                    {"role": "user", "content": payload.query},
                ],
            },
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Research AI provider request failed.")
    summary = resp.json()["choices"][0]["message"]["content"]
    report = ResearchReport(user_id=current_user.id, query=payload.query, status="completed", summary=summary, sources=[])
    db.add(report)
    db.commit()
    db.refresh(report)
    return {"id": report.id, "query": report.query, "status": report.status, "summary": report.summary, "sources": []}


@router.get("/images")
def list_images(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(GeneratedImage).filter(GeneratedImage.user_id == current_user.id).order_by(GeneratedImage.created_at.desc()).all()
    return [{"id": r.id, "prompt": r.prompt, "image_url": r.image_url, "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/images/generate", status_code=201)
async def generate_image(payload: ImageGenRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    if not settings.OPENAI_API_KEY:
        raise HTTPException(
            status_code=503,
            detail="Create Image requires OPENAI_API_KEY configured in backend/.env.",
        )
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            "https://api.openai.com/v1/images/generations",
            headers={"Authorization": f"Bearer {settings.OPENAI_API_KEY}"},
            json={"model": settings.OPENAI_IMAGE_MODEL, "prompt": payload.prompt, "size": "1024x1024"},
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Image generation provider failed.")
    item = resp.json().get("data", [{}])[0]
    url = item.get("url") or (f"data:image/png;base64,{item['b64_json']}" if item.get("b64_json") else None)
    row = GeneratedImage(user_id=current_user.id, prompt=payload.prompt, image_url=url)
    db.add(row)
    db.commit()
    db.refresh(row)
    return {"id": row.id, "prompt": row.prompt, "image_url": row.image_url}


@router.post("/privacy/cookie-consent")
def save_cookie_consent(payload: CookieConsentIn, db: Session = Depends(get_db)):
    row = CookieConsent(**payload.model_dump())
    db.add(row)
    db.commit()
    return {"status": "recorded"}
@router.get("/jobs/search")
async def search_arbeitnow_jobs(
    query: str = Query("", description="Keyword, e.g. backend, python, software"),
    remote_only: bool = Query(False, description="Set true for remote jobs only"),
    visa_sponsorship: bool = Query(False, description="Set true for visa sponsorship"),
    page: int = Query(1, ge=1),
):
    params = {"page": page}
    if visa_sponsorship:
        params["visa_sponsorship"] = "true"

    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(ARBEITNOW_URL, params=params)

    if resp.status_code != 200:
        raise HTTPException(
            status_code=resp.status_code,
            detail=f"Arbeitnow API error: {resp.status_code}",
        )

    jobs = resp.json().get("data", [])
    q = query.strip().lower()

    results = []
    for job in jobs:
        if remote_only and not job.get("remote"):
            continue
        if q:
            haystack = " ".join([
                job.get("title", ""),
                job.get("company_name", ""),
                " ".join(job.get("tags", [])),
                job.get("location", ""),
            ]).lower()
            if q not in haystack:
                continue

        results.append({
            "slug": job.get("slug"),
            "title": job.get("title"),
            "company": job.get("company_name"),
            "location": job.get("location"),
            "remote": job.get("remote"),
            "tags": job.get("tags", []),
            "job_types": job.get("job_types", []),
            "apply_link": job.get("url"),
            "description": job.get("description"),
            "created_at": job.get("created_at"),
        })

    return {"count": len(results), "jobs": results}