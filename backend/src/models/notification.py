"""Notification model."""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base


class Notification(Base):
    __tablename__ = "notifications"

    id = Column(Integer, primary_key=True, index=True)
    change_id = Column(Integer, ForeignKey("changes.id", ondelete="CASCADE"), nullable=False)
    user_id = Column(Integer, nullable=True, index=True)   # NULL = legacy/shared
    priority_level = Column(String(10), nullable=False, index=True)
    message = Column(Text, nullable=False)
    delivery_status = Column(String(20), default="pending", index=True)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    is_read = Column(Boolean, default=False)

    change = relationship("Change", back_populates="notifications")

    def __repr__(self):
        return f"<Notification(id={self.id}, priority='{self.priority_level}', user_id={self.user_id})>"
