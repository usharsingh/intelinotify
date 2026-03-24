"""Email delivery service — DB-backed per-user settings."""
import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List
from dataclasses import dataclass, field

logger = logging.getLogger(__name__)


@dataclass
class NotificationSettings:
    email_enabled: bool = False
    smtp_host: str = ""
    smtp_port: int = 587
    smtp_user: str = ""
    smtp_password: str = ""
    smtp_from_name: str = "IntelliNotify"
    email_recipients: List[str] = field(default_factory=list)
    notify_high: bool = True
    notify_medium: bool = True
    notify_low: bool = False
    slack_enabled: bool = False
    slack_webhook_url: str = ""
    webhook_enabled: bool = False
    webhook_url: str = ""


def _get_db_row(user_id: int):
    """Get or create the DB settings row for a user."""
    from ..database import SessionLocal
    from ..models.notification_settings import UserNotificationSettings
    db = SessionLocal()
    try:
        row = db.query(UserNotificationSettings).filter(
            UserNotificationSettings.user_id == user_id
        ).first()
        if not row:
            row = UserNotificationSettings(user_id=user_id)
            db.add(row)
            db.commit()
            db.refresh(row)
        return row, db
    except Exception:
        db.close()
        raise


def get_settings(user_id: int) -> NotificationSettings:
    row, db = _get_db_row(user_id)
    try:
        recipients = [r.strip() for r in (row.email_recipients or "").split(",") if r.strip()]
        return NotificationSettings(
            email_enabled=row.email_enabled,
            smtp_host=row.smtp_host or "",
            smtp_port=row.smtp_port or 587,
            smtp_user=row.smtp_user or "",
            smtp_password=row.smtp_password or "",
            smtp_from_name=row.smtp_from_name or "IntelliNotify",
            email_recipients=recipients,
            notify_high=row.notify_high,
            notify_medium=row.notify_medium,
            notify_low=row.notify_low,
            slack_enabled=row.slack_enabled,
            slack_webhook_url=row.slack_webhook_url or "",
            webhook_enabled=row.webhook_enabled,
            webhook_url=row.webhook_url or "",
        )
    finally:
        db.close()


def save_settings(user_id: int, settings: NotificationSettings) -> None:
    from ..database import SessionLocal
    from ..models.notification_settings import UserNotificationSettings
    db = SessionLocal()
    try:
        row = db.query(UserNotificationSettings).filter(
            UserNotificationSettings.user_id == user_id
        ).first()
        if not row:
            row = UserNotificationSettings(user_id=user_id)
            db.add(row)

        row.email_enabled = settings.email_enabled
        row.smtp_host = settings.smtp_host
        row.smtp_port = settings.smtp_port
        row.smtp_user = settings.smtp_user
        row.smtp_password = settings.smtp_password
        row.smtp_from_name = settings.smtp_from_name
        row.email_recipients = ",".join(settings.email_recipients)
        row.notify_high = settings.notify_high
        row.notify_medium = settings.notify_medium
        row.notify_low = settings.notify_low
        row.slack_enabled = settings.slack_enabled
        row.slack_webhook_url = settings.slack_webhook_url
        row.webhook_enabled = settings.webhook_enabled
        row.webhook_url = settings.webhook_url

        db.commit()
    finally:
        db.close()


def send_change_notification(user_id: int, url: str, priority_level: str, message: str) -> bool:
    s = get_settings(user_id)
    if not s.email_enabled or not s.smtp_host or not s.smtp_user or not s.smtp_password:
        return False
    if not s.email_recipients:
        return False
    level_map = {"HIGH": s.notify_high, "MEDIUM": s.notify_medium, "LOW": s.notify_low}
    if not level_map.get(priority_level, False):
        return False

    priority_emoji = {"HIGH": "🔴", "MEDIUM": "🟡", "LOW": "🟢"}.get(priority_level, "⚪")
    subject = f"{priority_emoji} [{priority_level}] Change detected on {url}"
    html_body = f"""
<html><body style="font-family:sans-serif;max-width:600px;margin:0 auto;padding:20px">
  <h2 style="color:#6366f1">IntelliNotify — Change Alert</h2>
  <table style="width:100%;border-collapse:collapse;margin-bottom:16px">
    <tr><td style="padding:8px;background:#f3f4f6;font-weight:bold">Website</td>
        <td style="padding:8px">{url}</td></tr>
    <tr><td style="padding:8px;background:#f3f4f6;font-weight:bold">Priority</td>
        <td style="padding:8px">{priority_emoji} {priority_level}</td></tr>
  </table>
  <div style="background:#f9fafb;border-left:4px solid #6366f1;padding:12px;margin-bottom:16px">
    <p style="margin:0">{message}</p>
  </div>
  <p style="color:#9ca3af;font-size:12px">IntelliNotify — Automated Website Monitoring</p>
</body></html>"""
    try:
        msg = MIMEMultipart("alternative")
        msg["From"] = f"{s.smtp_from_name} <{s.smtp_user}>"
        msg["To"] = ", ".join(s.email_recipients)
        msg["Subject"] = subject
        msg.attach(MIMEText(html_body, "html"))
        with smtplib.SMTP(s.smtp_host, s.smtp_port, timeout=10) as server:
            server.ehlo()
            server.starttls()
            server.login(s.smtp_user, s.smtp_password)
            server.send_message(msg)
        logger.info(f"Email sent to {s.email_recipients} for user {user_id} / {url}")
        return True
    except Exception as e:
        logger.error(f"Email send failed for user {user_id}: {e}")
        return False


def send_slack_notification(user_id: int, url: str, priority_level: str, message: str) -> bool:
    import requests
    s = get_settings(user_id)
    if not s.slack_enabled or not s.slack_webhook_url:
        return False
    color = {"HIGH": "danger", "MEDIUM": "warning", "LOW": "good"}.get(priority_level, "good")
    try:
        payload = {"attachments": [{"color": color, "title": f"Change: {url}", "text": message,
                                    "fields": [{"title": "Priority", "value": priority_level, "short": True}],
                                    "footer": "IntelliNotify"}]}
        requests.post(s.slack_webhook_url, json=payload, timeout=10).raise_for_status()
        logger.info(f"Slack sent for user {user_id}")
        return True
    except Exception as e:
        logger.error(f"Slack failed for user {user_id}: {e}")
        return False


def send_webhook_notification(user_id: int, url: str, priority_level: str, message: str) -> bool:
    import requests
    s = get_settings(user_id)
    if not s.webhook_enabled or not s.webhook_url:
        return False
    try:
        requests.post(s.webhook_url, json={"url": url, "priority": priority_level,
                                           "message": message, "source": "intellinotify"}, timeout=10).raise_for_status()
        logger.info(f"Webhook sent for user {user_id}")
        return True
    except Exception as e:
        logger.error(f"Webhook failed for user {user_id}: {e}")
        return False
