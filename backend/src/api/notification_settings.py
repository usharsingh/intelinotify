"""Notification settings API — per-user SMTP / Slack / Webhook config."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from typing import List, Optional
import logging

from .auth import require_user
from ..core.email_service import (
    NotificationSettings,
    get_settings,
    save_settings,
    send_change_notification,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/notification-settings", tags=["notification-settings"])


class NotificationSettingsRequest(BaseModel):
    email_enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "IntelliNotify"
    email_recipients: List[str] = []
    notify_high: bool = True
    notify_medium: bool = True
    notify_low: bool = False
    slack_enabled: bool = False
    slack_webhook_url: str = ""
    webhook_enabled: bool = False
    webhook_url: str = ""


class NotificationSettingsResponse(NotificationSettingsRequest):
    smtp_password: str = ""  # masked on read


@router.get("", response_model=NotificationSettingsResponse)
async def get_notification_settings(current_user = Depends(require_user)):
    s = get_settings(current_user.id)
    data = NotificationSettingsResponse(
        email_enabled=s.email_enabled,
        smtp_host=s.smtp_host,
        smtp_port=s.smtp_port,
        smtp_user=s.smtp_user,
        smtp_password="••••••••" if s.smtp_password else "",
        smtp_from_name=s.smtp_from_name,
        email_recipients=s.email_recipients,
        notify_high=s.notify_high,
        notify_medium=s.notify_medium,
        notify_low=s.notify_low,
        slack_enabled=s.slack_enabled,
        slack_webhook_url=s.slack_webhook_url,
        webhook_enabled=s.webhook_enabled,
        webhook_url=s.webhook_url,
    )
    return data


@router.put("", response_model=NotificationSettingsResponse)
async def update_notification_settings(
    body: NotificationSettingsRequest,
    current_user = Depends(require_user),
):
    existing = get_settings(current_user.id)
    # Don't overwrite password if masked placeholder sent
    password = body.smtp_password if body.smtp_password and body.smtp_password != "••••••••" else existing.smtp_password

    s = NotificationSettings(
        email_enabled=body.email_enabled,
        smtp_host=body.smtp_host,
        smtp_port=body.smtp_port,
        smtp_user=body.smtp_user,
        smtp_password=password,
        smtp_from_name=body.smtp_from_name,
        email_recipients=body.email_recipients,
        notify_high=body.notify_high,
        notify_medium=body.notify_medium,
        notify_low=body.notify_low,
        slack_enabled=body.slack_enabled,
        slack_webhook_url=body.slack_webhook_url,
        webhook_enabled=body.webhook_enabled,
        webhook_url=body.webhook_url,
    )
    save_settings(current_user.id, s)
    logger.info(f"Notification settings updated for user {current_user.id}")
    return NotificationSettingsResponse(
        **{k: v for k, v in s.__dict__.items() if k != "smtp_password"},
        smtp_password="••••••••" if s.smtp_password else "",
    )


@router.post("/test-email")
async def test_email(
    body: NotificationSettingsRequest = NotificationSettingsRequest(),
    current_user = Depends(require_user),
):
    """Send a test email. Uses request body values if provided, otherwise falls back to saved settings."""
    import smtplib
    from email.mime.text import MIMEText
    from email.mime.multipart import MIMEMultipart

    # Merge: body overrides saved, but keep saved password if masked placeholder sent
    saved = get_settings(current_user.id)

    host = body.smtp_host or saved.smtp_host
    port = body.smtp_port or saved.smtp_port
    user = body.smtp_user or saved.smtp_user
    password = body.smtp_password if body.smtp_password and body.smtp_password != "••••••••" else saved.smtp_password
    from_name = body.smtp_from_name or saved.smtp_from_name or "IntelliNotify"
    enabled = body.email_enabled if body.smtp_host else saved.email_enabled
    recipients = body.email_recipients if body.email_recipients else saved.email_recipients

    if not enabled:
        raise HTTPException(status_code=400, detail="Email notifications are disabled — toggle 'Enable Email Notifications' on")
    if not host:
        raise HTTPException(status_code=400, detail="SMTP host is not configured")
    if not user:
        raise HTTPException(status_code=400, detail="SMTP username is not configured")
    if not password:
        raise HTTPException(status_code=400, detail="SMTP password is not configured")
    if not recipients:
        raise HTTPException(status_code=400, detail="No recipients configured")

    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = f"{from_name} <{user}>"
        msg["To"] = ", ".join(recipients)
        msg["Subject"] = "✅ IntelliNotify — Test Email"
        msg.attach(MIMEText(
            "<html><body style='font-family:sans-serif;padding:20px'>"
            "<h2 style='color:#6366f1'>Test Email</h2>"
            "<p>Your IntelliNotify email notifications are configured correctly.</p>"
            "</body></html>",
            "html"
        ))
        with smtplib.SMTP(host, port, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(user, password)
            server.send_message(msg)
        return {"message": f"Test email sent to {', '.join(recipients)}"}
    except smtplib.SMTPAuthenticationError:
        raise HTTPException(status_code=400, detail="SMTP authentication failed — check your username and password (Gmail: use an App Password)")
    except smtplib.SMTPConnectError:
        raise HTTPException(status_code=400, detail=f"Could not connect to {host}:{port} — check SMTP host and port")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to send test email: {str(e)}")
