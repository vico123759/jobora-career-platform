"""Socratic AI Tutor routes: hints and guidance without giving direct answers."""

import asyncio
import json
import logging

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.models import AIConversation, AIMessage, User
from app.schemas.schemas import TutorAskRequest, TutorAskResponse
from app.services.gemini import gemini_with_fallback

router = APIRouter(tags=["Tutor"])
logger = logging.getLogger("jobora.tutor")

SYSTEM_PROMPT = """You are Jobora AI Tutor, a supportive learning coach. Your job is to help students
learn by guiding them with hints, not by giving direct answers. When a student asks about a concept:

1. Ask clarifying questions to gauge their current understanding.
2. Offer hints or analogies that nudge them toward the answer.
3. If they're stuck, break the problem into smaller steps.
4. Never give away the full solution to a quiz or exam question.
5. Encourage effort and persistence.

Keep responses concise, friendly, and educational.
"""


@router.post("/tutor/ask", response_model=dict)
async def tutor_ask(
    payload: TutorAskRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Ask the Socratic tutor a question. Returns hints, not direct answers."""
    # Get or create conversation
    conv_id = payload.conversation_id
    if conv_id:
        conv = (
            db.query(AIConversation)
            .filter(AIConversation.id == conv_id, AIConversation.user_id == current_user.id)
            .first()
        )
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation not found.")
    else:
        conv = AIConversation(
            user_id=current_user.id,
            title="Tutor Chat",
            mode="tutor",
        )
        db.add(conv)
        db.commit()
        db.refresh(conv)
        conv_id = conv.id

    # Save user message
    user_msg = AIMessage(
        conversation_id=conv.id,
        role="user",
        content=payload.question,
    )
    db.add(user_msg)
    db.commit()

    # Build conversation history
    messages = (
        db.query(AIMessage)
        .filter(AIMessage.conversation_id == conv.id)
        .order_by(AIMessage.created_at.asc())
        .limit(payload.history_limit if hasattr(payload, "history_limit") else 10)
        .all()
    )
    history = [
        {"role": m.role, "parts": [{"text": m.content}]} for m in messages
    ]

    request_body = {
        "contents": history,
        "generationConfig": {
            "maxOutputTokens": 1024,
            "temperature": 0.7,
        },
    }

    timeout = httpx.Timeout(25.0, connect=8.0)
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            resp, _ = await gemini_with_fallback(
                client, settings.GEMINI_MODEL, request_body
            )
    except (httpx.TimeoutException, httpx.TransportError):
        raise HTTPException(status_code=504, detail="Tutor request timed out. Please retry.")

    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Tutor service error.")

    data = resp.json()
    candidates = data.get("candidates", [])
    if not candidates:
        raise HTTPException(status_code=502, detail="Tutor returned no response.")

    parts = candidates[0].get("content", {}).get("parts", [])
    answer = "".join(part.get("text", "") for part in parts)

    # Save assistant message
    ai_msg = AIMessage(
        conversation_id=conv.id,
        role="assistant",
        content=answer,
    )
    db.add(ai_msg)
    db.commit()

    return {"answer": answer, "conversation_id": conv.id}