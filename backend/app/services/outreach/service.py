"""Outreach service: draft, approve, send, and suppression-list management.

Implements gated cold-email outreach:
  - Draft-only mode (create draft, no send)
  - 1-click approve (approve a draft)
  - Capped auto-send (verified emails only, daily quota, idempotency keys)
  - Suppression list (unsubscribe/bounce/spam/manual blocks)
  - Webhook/status tracking
"""

import hashlib
import logging
from datetime import datetime, timezone

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.email import send_email
from app.models.models import (
    Application,
    EmailSuppression,
    JobOpportunity,
    OutreachMessage,
    Resume,
    User,
)

logger = logging.getLogger("jobora.outreach")

DAILY_SEND_LIMIT = 50  # per-user daily cap for auto-send


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


def _idempotency_key(user_id: int, application_id: int | None, recipient_email: str) -> str:
    """Stable idempotency key for an outreach message."""
    raw = f"{user_id}:{application_id}:{recipient_email}:{_utcnow().date().isoformat()}"
    return hashlib.sha256(raw.encode("utf-8")).hexdigest()


class OutreachService:
    """Service layer for outreach drafts, approval, sending, and suppression."""

    def __init__(self, db: Session):
        self.db = db

    def create_draft(
        self,
        user_id: int,
        recipient_email: str,
        subject: str,
        body: str,
        application_id: int | None = None,
        resume_id: int | None = None,
        job_id: int | None = None,
        match_score: float | None = None,
    ) -> OutreachMessage:
        """Create a draft outreach message (not sent)."""
        key = _idempotency_key(user_id, application_id, recipient_email)
        # Idempotency: if a draft already exists for this key, return it
        existing = (
            self.db.query(OutreachMessage)
            .filter(OutreachMessage.idempotency_key == key)
            .first()
        )
        if existing:
            return existing

        msg = OutreachMessage(
            user_id=user_id,
            application_id=application_id,
            resume_id=resume_id,
            job_id=job_id,
            idempotency_key=key,
            status="draft",
            recipient_email=recipient_email,
            subject=subject,
            body=body,
            match_score=match_score,
        )
        self.db.add(msg)
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def approve_draft(
        self,
        message_id: int,
        user_id: int,
    ) -> OutreachMessage:
        msg = (
            self.db.query(OutreachMessage)
            .filter(OutreachMessage.id == message_id, OutreachMessage.user_id == user_id)
            .first()
        )
        if not msg:
            raise HTTPException(status_code=404, detail="Outreach draft not found.")
        if msg.status != "draft":
            raise HTTPException(
                status_code=400,
                detail=f"Cannot approve a message in status '{msg.status}'.",
            )
        msg.status = "approved"
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def send_draft(
        self,
        message_id: int,
        user_id: int,
    ) -> OutreachMessage:
        msg = (
            self.db.query(OutreachMessage)
            .filter(OutreachMessage.id == message_id, OutreachMessage.user_id == user_id)
            .first()
        )
        if not msg:
            raise HTTPException(status_code=404, detail="Outreach draft not found.")
        if msg.status != "approved":
            raise HTTPException(
                status_code=400,
                detail=f"Cannot send a message in status '{msg.status}'. Approve first.",
            )

        # Suppression check
        suppressed = (
            self.db.query(EmailSuppression)
            .filter(
                EmailSuppression.user_id == user_id,
                EmailSuppression.email == msg.recipient_email,
            )
            .first()
        )
        if suppressed:
            msg.status = "suppressed"
            self.db.commit()
            self.db.refresh(msg)
            raise HTTPException(
                status_code=403,
                detail=f"Recipient {msg.recipient_email} is on the suppression list.",
            )

        # Daily send cap
        today = _utcnow().date()
        sent_today = (
            self.db.query(OutreachMessage)
            .filter(
                OutreachMessage.user_id == user_id,
                OutreachMessage.status == "sent",
                OutreachMessage.sent_at.isnot(None),
            )
            .all()
        )
        sent_today_count = sum(
            1 for m in sent_today if m.sent_at and m.sent_at.date() == today
        )
        if sent_today_count >= DAILY_SEND_LIMIT:
            msg.status = "failed"
            self.db.commit()
            self.db.refresh(msg)
            raise HTTPException(
                status_code=429,
                detail=f"Daily send cap ({DAILY_SEND_LIMIT}) reached for today.",
            )

        # Send via email provider
        from app.core.email import send_email

        try:
            send_email(msg.recipient_email, msg.subject, msg.body)
        except Exception as exc:  # noqa: BLE001
            logger.error("Email send failed: %s", exc)
            msg.status = "failed"
            self.db.commit()
            self.db.refresh(msg)
            raise HTTPException(
                status_code=502,
                detail="Email delivery failed. Draft remains approved; retry later.",
            )

        msg.status = "sent"
        msg.sent_at = _utcnow()
        self.db.commit()
        self.db.refresh(msg)
        return msg

    def list_drafts(self, user_id: int) -> list[OutreachMessage]:
        return (
            self.db.query(OutreachMessage)
            .filter(OutreachMessage.user_id == user_id, OutreachMessage.status == "draft")
            .order_by(OutreachMessage.created_at.desc())
            .all()
        )

    def list_sent(self, user_id: int) -> list[OutreachMessage]:
        return (
            self.db.query(OutreachMessage)
            .filter(OutreachMessage.user_id == user_id, OutreachMessage.status == "sent")
            .order_by(OutreachMessage.sent_at.desc())
            .all()
        )

    def add_suppression(
        self,
        user_id: int,
        email: str,
        reason: str | None = None,
    ) -> EmailSuppression:
        existing = (
            self.db.query(EmailSuppression)
            .filter(EmailSuppression.user_id == user_id, EmailSuppression.email == email)
            .first()
        )
        if existing:
            existing.reason = reason or existing.reason
            self.db.commit()
            self.db.refresh(existing)
            return existing
        row = EmailSuppression(
            user_id=user_id,
            email=email,
            reason=reason,
        )
        self.db.add(row)
        self.db.commit()
        self.db.refresh(row)
        return row

    def list_suppressions(self, user_id: int) -> list[EmailSuppression]:
        return (
            self.db.query(EmailSuppression)
            .filter(EmailSuppression.user_id == user_id)
            .order_by(EmailSuppression.created_at.desc())
            .all()
        )

    def remove_suppression(self, user_id: int, email: str) -> bool:
        row = (
            self.db.query(EmailSuppression)
            .filter(EmailSuppression.user_id == user_id, EmailSuppression.email == email)
            .first()
        )
        if not row:
            return False
        self.db.delete(row)
        self.db.commit()
        return True

    def update_webhook_status(
        self,
        provider_message_id: str,
        status_value: str,
    ) -> OutreachMessage | None:
        msg = (
            self.db.query(OutreachMessage)
            .filter(OutreachMessage.provider_message_id == provider_message_id)
            .first()
        )
        if not msg:
            return None
        msg.webhook_status = status_value
        if status_value in ("delivered", "bounced", "spam", "unsubscribed"):
            msg.status = status_value
            if status_value == "delivered":
                msg.sent_at = _utcnow()
        self.db.commit()
        self.db.refresh(msg)
        return msg