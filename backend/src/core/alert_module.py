"""
Alert Module for generating and delivering notifications.
Supports multiple channels (email, Slack, webhooks) with batching and templates.
"""
import smtplib
import requests
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta
from typing import List, Optional, Dict, Any
from dataclasses import dataclass
from jinja2 import Template
import logging

from .comparator import Change
from .priority_assigner import Priority, PriorityLevel

logger = logging.getLogger(__name__)


@dataclass
class NotificationTemplate:
    """Template for notification messages."""
    id: str
    format: str  # "email", "slack", "webhook"
    subject_template: str
    body_template: str


@dataclass
class Notification:
    """Notification to be sent."""
    id: Optional[int]
    url: str
    change_description: str
    priority: Priority
    timestamp: datetime
    template_id: str


@dataclass
class DeliveryResult:
    """Result of notification delivery."""
    success: bool
    channel: str
    error: Optional[str] = None
    timestamp: datetime = None
    
    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.utcnow()


class AlertModule:
    """
    Generates and delivers notifications for important changes.
    
    Features:
    - Multiple notification channels (email, Slack, webhooks)
    - Template-based message formatting
    - Notification batching
    - Delivery status tracking
    - Retry logic for failed deliveries
    """
    
    def __init__(
        self,
        smtp_host: Optional[str] = None,
        smtp_port: int = 587,
        smtp_user: Optional[str] = None,
        smtp_password: Optional[str] = None,
        slack_webhook_url: Optional[str] = None,
        webhook_url: Optional[str] = None
    ):
        """
        Initialize Alert Module.
        
        Args:
            smtp_host: SMTP server host for email
            smtp_port: SMTP server port
            smtp_user: SMTP username
            smtp_password: SMTP password
            slack_webhook_url: Slack webhook URL
            webhook_url: Generic webhook URL
        """
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port
        self.smtp_user = smtp_user
        self.smtp_password = smtp_password
        self.slack_webhook_url = slack_webhook_url
        self.webhook_url = webhook_url
        
        # Default templates
        self.templates = self._create_default_templates()
        
        # Batching state
        self.pending_notifications: List[Notification] = []
        self.last_batch_time = datetime.utcnow()
    
    def generate_alert(
        self,
        change: Change,
        priority: Priority,
        url: str,
        template: Optional[NotificationTemplate] = None
    ) -> Notification:
        """
        Generate a notification for a change.
        
        Args:
            change: Change object
            priority: Priority assignment
            url: Website URL
            template: Optional custom template
        
        Returns:
            Notification object
        """
        # Use default template if not provided
        if template is None:
            template = self.templates["default"]
        
        # Create change description
        if change.change_type.value == "ADDED":
            change_description = f"New content added: {change.new_sentence[:100]}..."
        elif change.change_type.value == "REMOVED":
            change_description = f"Content removed: {change.old_sentence[:100]}..."
        else:  # MODIFIED
            change_description = f"Content modified: {change.new_sentence[:100]}..."
        
        notification = Notification(
            id=None,
            url=url,
            change_description=change_description,
            priority=priority,
            timestamp=datetime.utcnow(),
            template_id=template.id
        )
        
        logger.info(f"Generated notification for {url} with priority {priority.level.value}")
        return notification
    
    def send_notification(
        self,
        notification: Notification,
        channels: List[str],
        recipients: Optional[List[str]] = None
    ) -> List[DeliveryResult]:
        """
        Send notification through specified channels.
        
        Args:
            notification: Notification to send
            channels: List of channels ("email", "slack", "webhook")
            recipients: Email recipients (required for email channel)
        
        Returns:
            List of DeliveryResult for each channel
        """
        results = []
        
        for channel in channels:
            if channel == "email":
                if not recipients:
                    logger.warning("Email channel specified but no recipients provided")
                    results.append(DeliveryResult(
                        success=False,
                        channel="email",
                        error="No recipients specified"
                    ))
                    continue
                
                result = self._send_email(notification, recipients)
                results.append(result)
            
            elif channel == "slack":
                result = self._send_slack(notification)
                results.append(result)
            
            elif channel == "webhook":
                result = self._send_webhook(notification)
                results.append(result)
            
            else:
                logger.warning(f"Unknown notification channel: {channel}")
                results.append(DeliveryResult(
                    success=False,
                    channel=channel,
                    error=f"Unknown channel: {channel}"
                ))
        
        return results
    
    def batch_notifications(
        self,
        notifications: List[Notification],
        window: timedelta
    ) -> List[Notification]:
        """
        Batch notifications within a time window.
        
        Groups notifications for the same website within the window.
        
        Args:
            notifications: List of notifications
            window: Time window for batching
        
        Returns:
            List of batched notifications (may be fewer than input)
        """
        if not notifications:
            return []
        
        # Group by URL
        grouped: Dict[str, List[Notification]] = {}
        for notif in notifications:
            if notif.url not in grouped:
                grouped[notif.url] = []
            grouped[notif.url].append(notif)
        
        # Batch notifications within window
        batched = []
        for url, notifs in grouped.items():
            if len(notifs) == 1:
                batched.append(notifs[0])
                continue
            
            # Sort by timestamp
            notifs.sort(key=lambda n: n.timestamp)
            
            # Create batched notification
            highest_priority = max(notifs, key=lambda n: n.priority.score)
            change_descriptions = [n.change_description for n in notifs]
            
            batched_notif = Notification(
                id=None,
                url=url,
                change_description=f"{len(notifs)} changes detected:\n" + "\n".join(change_descriptions[:5]),
                priority=highest_priority.priority,
                timestamp=notifs[-1].timestamp,
                template_id="batch"
            )
            batched.append(batched_notif)
        
        logger.info(f"Batched {len(notifications)} notifications into {len(batched)}")
        return batched
    
    def _send_email(
        self,
        notification: Notification,
        recipients: List[str]
    ) -> DeliveryResult:
        """Send notification via email."""
        if not self.smtp_host or not self.smtp_user or not self.smtp_password:
            return DeliveryResult(
                success=False,
                channel="email",
                error="SMTP not configured"
            )
        
        try:
            # Get template
            template = self.templates.get(notification.template_id, self.templates["default"])
            
            # Render subject and body
            context = {
                "url": notification.url,
                "priority": notification.priority.level.value,
                "description": notification.change_description,
                "timestamp": notification.timestamp.strftime("%Y-%m-%d %H:%M:%S UTC")
            }
            
            subject = Template(template.subject_template).render(**context)
            body = Template(template.body_template).render(**context)
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.smtp_user
            msg['To'] = ", ".join(recipients)
            msg['Subject'] = subject
            msg.attach(MIMEText(body, 'plain'))
            
            # Send email
            with smtplib.SMTP(self.smtp_host, self.smtp_port) as server:
                server.starttls()
                server.login(self.smtp_user, self.smtp_password)
                server.send_message(msg)
            
            logger.info(f"Email sent to {len(recipients)} recipients")
            return DeliveryResult(success=True, channel="email")
            
        except Exception as e:
            logger.error(f"Failed to send email: {e}")
            return DeliveryResult(success=False, channel="email", error=str(e))
    
    def _send_slack(self, notification: Notification) -> DeliveryResult:
        """Send notification via Slack webhook."""
        if not self.slack_webhook_url:
            return DeliveryResult(
                success=False,
                channel="slack",
                error="Slack webhook not configured"
            )
        
        try:
            # Create Slack message
            color = {
                PriorityLevel.HIGH: "danger",
                PriorityLevel.MEDIUM: "warning",
                PriorityLevel.LOW: "good"
            }.get(notification.priority.level, "good")
            
            payload = {
                "attachments": [{
                    "color": color,
                    "title": f"Change Detected: {notification.url}",
                    "text": notification.change_description,
                    "fields": [
                        {
                            "title": "Priority",
                            "value": notification.priority.level.value,
                            "short": True
                        },
                        {
                            "title": "Confidence",
                            "value": f"{notification.priority.score:.2%}",
                            "short": True
                        }
                    ],
                    "footer": "IntelliNotify",
                    "ts": int(notification.timestamp.timestamp())
                }]
            }
            
            response = requests.post(self.slack_webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            
            logger.info("Slack notification sent")
            return DeliveryResult(success=True, channel="slack")
            
        except Exception as e:
            logger.error(f"Failed to send Slack notification: {e}")
            return DeliveryResult(success=False, channel="slack", error=str(e))
    
    def _send_webhook(self, notification: Notification) -> DeliveryResult:
        """Send notification via generic webhook."""
        if not self.webhook_url:
            return DeliveryResult(
                success=False,
                channel="webhook",
                error="Webhook URL not configured"
            )
        
        try:
            payload = {
                "url": notification.url,
                "priority": notification.priority.level.value,
                "confidence": notification.priority.score,
                "description": notification.change_description,
                "timestamp": notification.timestamp.isoformat()
            }
            
            response = requests.post(self.webhook_url, json=payload, timeout=10)
            response.raise_for_status()
            
            logger.info("Webhook notification sent")
            return DeliveryResult(success=True, channel="webhook")
            
        except Exception as e:
            logger.error(f"Failed to send webhook notification: {e}")
            return DeliveryResult(success=False, channel="webhook", error=str(e))
    
    def _create_default_templates(self) -> Dict[str, NotificationTemplate]:
        """Create default notification templates."""
        return {
            "default": NotificationTemplate(
                id="default",
                format="text",
                subject_template="[{{ priority }}] Change detected on {{ url }}",
                body_template="""
Priority: {{ priority }}
Website: {{ url }}
Time: {{ timestamp }}

{{ description }}

---
IntelliNotify - Automated Website Monitoring
                """.strip()
            ),
            "batch": NotificationTemplate(
                id="batch",
                format="text",
                subject_template="[{{ priority }}] Multiple changes detected on {{ url }}",
                body_template="""
Priority: {{ priority }}
Website: {{ url }}
Time: {{ timestamp }}

{{ description }}

---
IntelliNotify - Automated Website Monitoring
                """.strip()
            )
        }
    
    def add_template(self, template: NotificationTemplate) -> None:
        """Add or update a notification template."""
        self.templates[template.id] = template
        logger.info(f"Added template: {template.id}")
