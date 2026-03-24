"""Notification schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class NotificationResponse(BaseModel):
    """Schema for notification response."""
    id: int
    change_id: int
    priority_level: str
    message: str
    delivery_status: str
    sent_at: Optional[datetime]
    created_at: datetime
    is_read: bool
    
    class Config:
        from_attributes = True


class NotificationUpdate(BaseModel):
    """Schema for updating notification."""
    is_read: Optional[bool] = None


class NotificationList(BaseModel):
    """Schema for list of notifications."""
    notifications: List[NotificationResponse]
    total: int
