"""Outreach routes: draft, approve, send, and suppression-list management."""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import settings
from app.db.session import get_db
from app.models.models import Application, JobOpportunity, OutreachMessage, Resume, User
from app.schemas.schemas import (
    OutreachApproveRequest,
    OutreachDraftCreate,
    OutreachDraftOut,
    OutreachSendRequest,
    OutreachSentOut,
    SuppressionCreate,
    SuppressionOut,
)
from app.services.outreach.service import OutreachService

router = APIRouter(tags=["Outreach"])


@router.post("/drafts", response_model=OutreachDraftOut, status_code=201)
def create_outreach_draft(
    payload: OutreachDraftCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Create (or retrieve existing idempotent) outreach draft."""
    service = OutreachService(db)
    # Validate application ownership if provided
    if payload.application_id is not None:
        app_row = (
            db.query(Application)
            .filter(
                Application.id == payload.application_id,
                Application.user_id == current_user.id,
            )
            .first()
        )
        if not app_row:
            raise HTTPException(status_code=404, detail="Application not found.")
    # Validate resume ownership if provided
    if payload.resume_id is not None:
        resume = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=404, detail="Resume not found.")
    # Validate job existence if provided
    if payload.job_id is not None:
        job = db.query(JobOpportunity).filter(JobOpportunity.id == payload.job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found.")
    return service.create_draft(
        user_id=current_user.id,
        application_id=payload.application_id,
        resume_id=payload.resume_id,
        job_id=payload.job_id,
        recipient_email=payload.recipient_email,
        subject=payload.subject,
        body=payload.body,
        match_score=payload.match_score,
    )


@router.get("/drafts", response_model=list[OutreachDraftOut])
def list_outreach_drafts(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List draft outreach messages for the current user."""
    service = OutreachService(db)
    return service.list_drafts(user_id=current_user.id)


@router.post("/drafts/{message_id}/approve", response_model=OutreachDraftOut)
def approve_outreach_draft(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Approve a draft for sending (1-click approval)."""
    service = OutreachService(db)
    try:
        return service.approve_draft(message_id=message_id, user_id=current_user.id)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@router.post("/drafts/{message_id}/send", response_model=OutreachSentOut)
def send_outreach_draft(
    message_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Send an approved draft (capped daily, suppression-checked)."""
    service = OutreachService(db)
    try:
        return service.send_draft(message_id=message_id, user_id=current_user.id)
    except HTTPException:
        raise
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(status_code=500, detail=str(exc))


@router.get("/sent", response_model=list[OutreachSentOut])
def list_sent_outreach(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List sent outreach messages for the current user."""
    service = OutreachService(db)
    return service.list_sent(user_id=current_user.id)


@router.post("/suppression", response_model=SuppressionOut, status_code=201)
def add_suppression(
    payload: SuppressionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Add an email to the suppression list (blocklist)."""
    service = OutreachService(db)
    return service.add_suppression(
        user_id=current_user.id,
        email=payload.email,
        reason=payload.reason,
    )


@router.get("/suppression", response_model=list[SuppressionOut])
def list_suppressions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """List suppression-list entries for the current user."""
    service = OutreachService(db)
    return service.list_suppressions(user_id=current_user.id)


@router.delete("/suppression/{email}", status_code=204)
def remove_suppression(
    email: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Remove an email from the suppression list."""
    service = OutreachService(db)
    ok = service.remove_suppression(user_id=current_user.id, email=email)
    if not ok:
        raise HTTPException(status_code=404, detail="Suppression entry not found.")
    return None


@router.post("/webhook/status")
def outreach_webhook(
    provider_message_id: str = Query(..., description="Provider message ID"),
    status: str = Query(..., description="Delivery status (delivered, bounced, spam, unsubscribed)"),
    db: Session = Depends(get_db),
):
    """Webhook endpoint for email provider status updates."""
    service = OutreachService(db)
    msg = service.update_webhook_status(provider_message_id=provider_message_id, status_value=status)
    if not msg:
        raise HTTPException(status_code=404, detail="Outreach message not found.")
    return {"status": "ok", "message_id": msg.id, "webhook_status": msg.webhook_status}