"""Per-user notification settings model."""
from sqlalchemy import Column, Integer, String, Boolean, Text, ForeignKey
from .base import Base


class UserNotificationSettings(Base):
    __tablename__ = "user_notification_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False, index=True)

    # Email
    email_enabled = Column(Boolean, default=False)
    smtp_host = Column(String(255), default="")
    smtp_port = Column(Integer, default=587)
    smtp_user = Column(String(255), default="")
    smtp_password = Column(Text, default="")
    smtp_from_name = Column(String(100), default="IntelliNotify")
    email_recipients = Column(Text, default="")  # comma-separated
    notify_high = Column(Boolean, default=True)
    notify_medium = Column(Boolean, default=True)
    notify_low = Column(Boolean, default=False)

    # Slack
    slack_enabled = Column(Boolean, default=False)
    slack_webhook_url = Column(Text, default="")

    # Webhook
    webhook_enabled = Column(Boolean, default=False)
    webhook_url = Column(Text, default="")
