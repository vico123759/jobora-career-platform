import logging
from email.utils import parseaddr

import httpx

from app.core.config import settings


logger = logging.getLogger(__name__)


class EmailDeliveryError(Exception):
    def __init__(self, status_code: int, detail: str):
        super().__init__(detail)
        self.status_code = status_code
        self.detail = detail


def _provider_credentials() -> tuple[str, str] | None:
    configured = settings.EMAIL_PROVIDER.strip().lower()
    providers = (
        ("resend", settings.RESEND_API_KEY.strip()),
        ("brevo", settings.BREVO_API_KEY.strip()),
        ("sendgrid", settings.SENDGRID_API_KEY.strip()),
    )
    available = {name: key for name, key in providers if key}

    if configured in available:
        return configured, available[configured]
    if configured:
        for name, key in providers:
            if key:
                return name, key
        return None
    for name, key in providers:
        if key:
            return name, key
    return None


def send_email(to_email: str, subject: str, html: str) -> None:
    credentials = _provider_credentials()
    if not credentials:
        if settings.ENVIRONMENT.lower() != "production":
            logger.warning("Email delivery skipped: no email API key configured")
            return
        raise EmailDeliveryError(503, "Email delivery is unavailable: no email API provider is configured.")

    provider, api_key = credentials
    sender = settings.EMAIL_FROM.strip() or settings.MAIL_FROM.strip()
    _, sender_address = parseaddr(sender)
    if not sender_address:
        raise EmailDeliveryError(503, "Email delivery is unavailable: EMAIL_FROM or MAIL_FROM is not configured.")

    if provider == "resend":
        url = "https://api.resend.com/emails"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {"from": sender, "to": [to_email], "subject": subject, "html": html}
    elif provider == "brevo":
        url = "https://api.brevo.com/v3/smtp/email"
        headers = {"api-key": api_key, "Content-Type": "application/json"}
        payload = {
            "sender": {"email": sender_address},
            "to": [{"email": to_email}],
            "subject": subject,
            "htmlContent": html,
        }
    else:
        url = "https://api.sendgrid.com/v3/mail/send"
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
        payload = {
            "personalizations": [{"to": [{"email": to_email}]}],
            "from": {"email": sender_address},
            "subject": subject,
            "content": [{"type": "text/html", "value": html}],
        }

    try:
        with httpx.Client(timeout=settings.EMAIL_TIMEOUT_SECONDS) as client:
            response = client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException:
        logger.error("Email provider request timed out: provider=%s", provider)
        raise EmailDeliveryError(503, f"{provider} email delivery timed out.")
    except httpx.HTTPError:
        logger.error("Email provider transport failure: provider=%s", provider)
        raise EmailDeliveryError(503, f"{provider} email delivery is temporarily unavailable.")

    logger.info("Email provider response: provider=%s status=%s", provider, response.status_code)
    if not response.is_success:
        raise EmailDeliveryError(502, f"{provider} email delivery failed (HTTP {response.status_code}).")
