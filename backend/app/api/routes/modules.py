import asyncio
import json
import logging
import random

import httpx
from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse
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
logger = logging.getLogger("jobora.ai")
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
    system_prompt = "You are Jobora AI. Answer the user's question directly, clearly, and concisely. Do not score, grade, or critique the user unless they explicitly ask you to evaluate an answer."
    contents = []
    for item in payload.history[-12:]:
        role = "model" if item.role == "assistant" else "user"
        text = item.text.strip()[:4000]
        if text:
            contents.append({"role": role, "parts": [{"text": text}]})
    contents.append({"role": "user", "parts": [{"text": payload.message.strip()}]})

    request_body = {"system_instruction": {"parts": [{"text": system_prompt}]}, "contents": contents}
    timeout = httpx.Timeout(60.0, connect=10.0)

    def provider_error(resp: httpx.Response) -> tuple[str, str]:
        code = "UPSTREAM_ERROR"
        message = "Gemini is temporarily unavailable. Please retry."
        try:
            data = resp.json()
            error = data.get("error", {})
            code = str(error.get("status") or error.get("code") or code)
            upstream_message = error.get("message")
            if upstream_message:
                message = str(upstream_message)[:300]
        except Exception:
            pass
        return code, message

    def structured_error(status: int, code: str, message: str, retryable: bool) -> dict:
        return {"status": status, "code": code, "message": message, "retryable": retryable}

    async def transient_request(client: httpx.AsyncClient, url: str, stream: bool = False):
        last_resp = None
        for attempt in range(3):
            try:
                if stream:
                    resp = await client.send(client.build_request("POST", url, headers={"x-goog-api-key": settings.GEMINI_API_KEY}, json=request_body), stream=True)
                else:
                    resp = await client.post(url, headers={"x-goog-api-key": settings.GEMINI_API_KEY}, json=request_body)
                if resp.status_code in (429, 503) and attempt < 2:
                    last_resp = resp
                    await resp.aclose()
                    await asyncio.sleep(min(0.35 * (2 ** attempt) + random.uniform(0, 0.15), 0.65))
                    continue
                return resp
            except (httpx.TimeoutException, httpx.TransportError):
                if attempt == 2:
                    raise
                await asyncio.sleep(min(0.35 * (2 ** attempt) + random.uniform(0, 0.15), 0.65))
        return last_resp

    primary = settings.GEMINI_MODEL
    fallback = settings.GEMINI_FALLBACK_MODEL.strip()

    if payload.stream:
        async def event_stream():
            async with httpx.AsyncClient(timeout=timeout) as client:
                selected_model = primary
                resp = await transient_request(client, f"https://generativelanguage.googleapis.com/v1beta/models/{selected_model}:streamGenerateContent?alt=sse", stream=True)
                if getattr(resp, "status_code", 200) == 503 and fallback and fallback != primary:
                    code, _ = provider_error(resp)
                    await resp.aclose()
                    selected_model = fallback
                    resp = await transient_request(client, f"https://generativelanguage.googleapis.com/v1beta/models/{selected_model}:streamGenerateContent?alt=sse", stream=True)
                if getattr(resp, "status_code", 200) != 200:
                    code, message = provider_error(resp)
                    error = structured_error(resp.status_code, code, message, resp.status_code in (429, 503))
                    yield f"event: error\ndata: {json.dumps(error)}\n\n"
                    await resp.aclose()
                    return
                logger.info("Gemini stream answered by model=%s", selected_model)
                async for line in resp.aiter_lines():
                    if not line.startswith("data:"):
                        continue
                    data = line[5:].strip()
                    if not data or data == "[DONE]":
                        continue
                    try:
                        provider_data = json.loads(data)
                        candidates = provider_data.get("candidates", [])
                        parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
                        text = "".join(part.get("text", "") for part in parts)
                        if text:
                            yield f"data: {json.dumps({'text': text})}\n\n"
                    except (json.JSONDecodeError, IndexError, AttributeError):
                        continue

        return StreamingResponse(event_stream(), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})

    url = f"https://generativelanguage.googleapis.com/v1beta/models/{primary}:generateContent"
    async with httpx.AsyncClient(timeout=timeout) as client:
        try:
            resp = await transient_request(client, url)
        except (httpx.TimeoutException, httpx.TransportError):
            raise HTTPException(status_code=504, detail=structured_error(504, "TIMEOUT", "Gemini timed out. Please retry.", True))

    if getattr(resp, "status_code", 200) == 503 and fallback and fallback != primary:
        async with httpx.AsyncClient(timeout=timeout) as client:
            try:
                fallback_resp = await transient_request(client, f"https://generativelanguage.googleapis.com/v1beta/models/{fallback}:generateContent")
                logger.info("Gemini fallback answered by model=%s", fallback)
                resp = fallback_resp
            except (httpx.TimeoutException, httpx.TransportError):
                raise HTTPException(status_code=504, detail=structured_error(504, "TIMEOUT", "Gemini timed out. Please retry.", True))

    if resp.status_code != 200:
        code, message = provider_error(resp)
        status = resp.status_code if resp.status_code in (429, 503) else 502
        raise HTTPException(status_code=status, detail=structured_error(status, code, message, status in (429, 503)))

    logger.info("Gemini request answered by model=%s", fallback if 'fallback_resp' in locals() and resp is fallback_resp else primary)
    candidates = resp.json().get("candidates", [])
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    reply = "".join(part.get("text", "") for part in parts)
    return {"reply": reply or "No response text returned.", "mode": payload.mode}


@router.get("/research")
def list_research(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(ResearchReport).filter(ResearchReport.user_id == current_user.id).order_by(ResearchReport.created_at.desc()).all()
    return [{"id": r.id, "query": r.query, "status": r.status, "summary": r.summary, "sources": r.sources or [], "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/research", status_code=201)
async def run_deep_research(payload: ResearchRequest, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    async with httpx.AsyncClient(timeout=45.0) as client:
        resp = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_MODEL}:generateContent",
            headers={"x-goog-api-key": settings.GEMINI_API_KEY},
            json={
                "system_instruction": {"parts": [{"text": "Produce a structured career/company research brief with Executive Summary, Key Findings, Risks/Opportunities, and clearly note any unverified facts. Do NOT invent URLs or citations."}]},
                "contents": [{"role": "user", "parts": [{"text": payload.query}]}],
            },
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Research AI provider request failed.")
    candidates = resp.json().get("candidates", [])
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    summary = "".join(part.get("text", "") for part in parts)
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
    async with httpx.AsyncClient(timeout=60.0) as client:
        resp = await client.post(
            f"https://generativelanguage.googleapis.com/v1beta/models/{settings.GEMINI_IMAGE_MODEL}:generateContent",
            headers={"x-goog-api-key": settings.GEMINI_API_KEY},
            json={
                "contents": [{"role": "user", "parts": [{"text": payload.prompt}]}],
                "generationConfig": {"responseModalities": ["TEXT", "IMAGE"]},
            },
        )
    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Image generation provider failed.")
    candidates = resp.json().get("candidates", [])
    parts = candidates[0].get("content", {}).get("parts", []) if candidates else []
    inline = next((part.get("inlineData") or part.get("inline_data") for part in parts if part.get("inlineData") or part.get("inline_data")), None)
    url = f"data:{inline.get('mimeType') or inline.get('mime_type') or 'image/png'};base64,{inline.get('data')}" if inline and inline.get("data") else None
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