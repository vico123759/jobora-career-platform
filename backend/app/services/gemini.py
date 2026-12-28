"""Reusable Gemini client wrapper with retry/backoff and fallback model support.

Extracted from app/api/routes/modules.py so it can be shared across scoring,
draft generation, and other AI features without duplicating HTTP logic.
"""

import asyncio
import json
import logging
import random
import time
from typing import Any

import httpx

from app.core.config import DEFAULT_GEMINI_MODEL, settings

logger = logging.getLogger("jobora.gemini")
GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"


def configured_gemini_model() -> str:
    return settings.GEMINI_MODEL.strip() or DEFAULT_GEMINI_MODEL


def gemini_provider_error(resp: httpx.Response) -> tuple[str, str]:
    code = "UPSTREAM_ERROR"
    message = "Gemini is temporarily unavailable. Please retry."
    try:
        data = resp.json()
        error = data.get("error", {})
        code = str(error.get("status") or error.get("code") or code)
        if error.get("message"):
            message = str(error["message"])[:300]
    except Exception:
        pass
    return code, message


def gemini_structured_error(status: int, code: str, message: str, retryable: bool) -> dict:
    return {"status": status, "code": code, "message": message, "retryable": retryable}


async def gemini_request(
    client: httpx.AsyncClient,
    url: str,
    body: dict,
    stream: bool = False,
) -> httpx.Response:
    last_resp = None
    for attempt in range(3):
        try:
            if stream:
                resp = await client.send(
                    client.build_request("POST", url, headers={"x-goog-api-key": settings.GEMINI_API_KEY}, json=body),
                    stream=True,
                )
            else:
                resp = await client.post(url, headers={"x-goog-api-key": settings.GEMINI_API_KEY}, json=body)
            if resp.status_code in (429, 503) and attempt < 2:
                last_resp = resp
                await resp.aclose()
                await asyncio.sleep(min(0.25 * (2 ** attempt) + random.uniform(0, 0.1), 0.5))
                continue
            resp.extensions["jobora_retry_count"] = attempt
            return resp
        except (httpx.TimeoutException, httpx.TransportError):
            if attempt == 2:
                raise
            await asyncio.sleep(min(0.35 * (2 ** attempt) + random.uniform(0, 0.15), 0.65))
    return last_resp


async def gemini_with_fallback(
    client: httpx.AsyncClient,
    primary_model: str,
    body: dict,
    stream: bool = False,
) -> tuple[httpx.Response, str]:
    primary_url = f"{GEMINI_BASE_URL}/{primary_model}:{'streamGenerateContent?alt=sse' if stream else 'generateContent'}"
    resp = await gemini_request(client, primary_url, body, stream=stream)
    fallback_model = settings.GEMINI_FALLBACK_MODEL.strip()
    if resp.status_code == 503 and fallback_model and fallback_model != primary_model:
        await resp.aclose()
        fallback_url = f"{GEMINI_BASE_URL}/{fallback_model}:{'streamGenerateContent?alt=sse' if stream else 'generateContent'}"
        resp = await gemini_request(client, fallback_url, body, stream=stream)
        logger.info("Gemini fallback model=%s status=%s", fallback_model, resp.status_code)
        return resp, fallback_model
    logger.info("Gemini model=%s status=%s", primary_model, resp.status_code)
    return resp, primary_model


async def score_resume_vs_job(
    client: httpx.AsyncClient,
    resume_text: str,
    job_title: str,
    company_name: str,
    job_description: str | None,
    work_mode_preference: str | None = None,
    preferred_locations: list[str] | None = None,
) -> dict[str, Any]:
    """Score how well a resume matches a job using Gemini.

    Returns a dict with:
      - score: float 0.0-1.0
      - reason: str short explanation
      - matched_skills: list[str]
      - missing_skills: list[str]
    """
    system_instruction = (
        "You are an expert career coach and recruiter. Given a resume and a job posting, "
        "score the fit from 0.0 (poor) to 1.0 (excellent). Consider skills, experience, "
        "location/work-mode fit, and seniority. Be honest and concise. "
        "Respond ONLY with valid JSON in this exact schema: "
        '{"score": float, "reason": str, "matched_skills": [str], "missing_skills": [str]}. '
        "No markdown, no extra text."
    )
    resume_section = f"RESUME:\n{resume_text[:6000]}" if resume_text else "RESUME: (not provided)"
    job_section = (
        f"JOB TITLE: {job_title}\n"
        f"COMPANY: {company_name}\n"
        f"WORK_MODE: {work_mode_preference or 'not specified'}\n"
        f"PREFERRED_LOCATIONS: {', '.join(preferred_locations) if preferred_locations else 'not specified'}\n"
        f"JOB DESCRIPTION:\n{job_description or '(not provided)'}"
    )
    contents = [
        {"role": "user", "parts": [{"text": f"{system_instruction}\n\n{resume_section}\n\n{job_section}"}]}
    ]
    request_body = {
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": 1024,
            "temperature": 0.2,
        },
    }
    timeout = httpx.Timeout(25.0, connect=8.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp, selected_model = await gemini_with_fallback(
                client, configured_gemini_model(), request_body
            )
    except (httpx.TimeoutException, httpx.TransportError):
        logger.warning("Gemini scoring request timed out or failed")
        return {
            "score": 0.0,
            "reason": "Scoring unavailable (Gemini request failed).",
            "matched_skills": [],
            "missing_skills": [],
        }
    if resp.status_code != 200:
        code, message = gemini_provider_error(resp)
        logger.warning("Gemini scoring failed: %s %s", code, message)
        return {
            "score": 0.0,
            "reason": f"Scoring unavailable ({code}).",
            "matched_skills": [],
            "missing_skills": [],
        }
    try:
        response_data = resp.json()
        candidates = response_data.get("candidates", [])
        if not candidates:
            return {
                "score": 0.0,
                "reason": "Scoring unavailable (empty Gemini response).",
                "matched_skills": [],
                "missing_skills": [],
            }
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts)
        parsed = json.loads(text)
        score = float(parsed.get("score", 0.0))
        score = max(0.0, min(1.0, score))
        return {
            "score": score,
            "reason": str(parsed.get("reason", ""))[:300],
            "matched_skills": list(parsed.get("matched_skills", []))[:10],
            "missing_skills": list(parsed.get("missing_skills", []))[:10],
        }
    except (json.JSONDecodeError, KeyError, IndexError, AttributeError, TypeError, ValueError) as exc:
        logger.warning("Gemini scoring parse error: %s", exc)
        return {
            "score": 0.0,
            "reason": "Scoring unavailable (parse error).",
            "matched_skills": [],
            "missing_skills": [],
        }


async def draft_outreach_email(
    client: httpx.AsyncClient,
    resume_text: str | None,
    job_title: str,
    company_name: str,
    job_description: str | None,
    recipient_name: str | None = None,
    sender_name: str | None = None,
) -> dict[str, Any]:
    """Draft a cold-email outreach message using Gemini.

    Returns a dict with subject and body.
    """
    resume_context = f"\nRESUME (for personalization):\n{resume_text[:4000]}" if resume_text else ""
    system_instruction = (
        "You are a professional career coach writing a concise, polite cold-email "
        "to a recruiter or hiring manager on behalf of a job candidate. "
        "Write a short, professional email (max 150 words) that introduces the candidate, "
        "highlights relevant fit, and asks for a brief conversation. "
        "Do NOT fabricate experience, salary, or contact details. "
        "Respond ONLY with valid JSON: {\"subject\": str, \"body\": str}. "
        "No markdown, no extra text."
    )
    user_content = (
        f"JOB TITLE: {job_title}\n"
        f"COMPANY: {company_name}\n"
        f"{resume_context}\n"
    )
    if recipient_name:
        user_content += f"\nRECIPIENT NAME: {recipient_name}"
    if sender_name:
        user_content += f"\nSENDER NAME: {sender_name}"
    contents = [{"role": "user", "parts": [{"text": f"{system_instruction}\n\n{user_content}"}]}]
    request_body = {
        "contents": contents,
        "generationConfig": {
            "maxOutputTokens": 1024,
            "temperature": 0.4,
        },
    }
    timeout = httpx.Timeout(25.0, connect=8.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp, selected_model = await gemini_with_fallback(
                client, configured_gemini_model(), request_body
            )
    except (httpx.TimeoutException, httpx.TransportError):
        logger.warning("Gemini draft request timed out or failed")
        return {
            "subject": f"Application for {job_title} at {company_name}",
            "body": f"Dear Hiring Manager,\n\nI am writing to express my interest in the {job_title} position at {company_name}.\n\nI would welcome the opportunity to discuss how my background aligns with your needs.\n\nBest regards,\n[Your Name]",
        }
    if resp.status_code != 200:
        code, message = gemini_provider_error(resp)
        logger.warning("Gemini draft failed: %s %s", code, message)
        return {
            "subject": f"Application for {job_title} at {company_name}",
            "body": f"Dear Hiring Manager,\n\nI am writing to express my interest in the {job_title} position at {company_name}.\n\nI would welcome the opportunity to discuss how my background aligns with your needs.\n\nBest regards,\n[Your Name]",
        }
    try:
        response_data = resp.json()
        candidates = response_data.get("candidates", [])
        if not candidates:
            return {
                "subject": f"Application for {job_title} at {company_name}",
                "body": f"Dear Hiring Manager,\n\nI am writing to express my interest in the {job_title} position at {company_name}.\n\nI would welcome the opportunity to discuss how my background aligns with your needs.\n\nBest regards,\n[Your Name]",
            }
        parts = candidates[0].get("content", {}).get("parts", [])
        text = "".join(part.get("text", "") for part in parts)
        parsed = json.loads(text)
        return {
            "subject": str(parsed.get("subject", f"Application for {job_title}"))[:200],
            "body": str(parsed.get("body", ""))[:3000],
        }
    except (json.JSONDecodeError, KeyError, IndexError, AttributeError, TypeError, ValueError) as exc:
        logger.warning("Gemini draft parse error: %s", exc)
        return {
            "subject": f"Application for {job_title} at {company_name}",
            "body": f"Dear Hiring Manager,\n\nI am writing to express my interest in the {job_title} position at {company_name}.\n\nI would welcome the opportunity to discuss how my background aligns with your needs.\n\nBest regards,\n[Your Name]",
        }