"""Monitored Website model."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base


class MonitoredWebsite(Base):
    __tablename__ = "monitored_websites"
    __table_args__ = (
        UniqueConstraint("url", "user_id", name="uq_website_url_user"),
    )

    id = Column(Integer, primary_key=True, index=True)
    url = Column(String(2048), nullable=False, index=True)
    user_id = Column(Integer, nullable=True, index=True)   # NULL = legacy/shared
    monitoring_interval = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    last_checked_at = Column(DateTime(timezone=True), nullable=True)

    snapshots = relationship("Snapshot", back_populates="website", cascade="all, delete-orphan")

    def __repr__(self):
        return f"<MonitoredWebsite(id={self.id}, url='{self.url}', user_id={self.user_id})>"
