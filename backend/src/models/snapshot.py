"""Snapshot model."""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey, JSON
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base


class Snapshot(Base):
    """Model for versioned content snapshots."""
    
    __tablename__ = "snapshots"
    
    id = Column(Integer, primary_key=True, index=True)
    website_id = Column(Integer, ForeignKey("monitored_websites.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    content_hash = Column(String(64), nullable=False, index=True)
    previous_snapshot_id = Column(Integer, ForeignKey("snapshots.id", ondelete="SET NULL"), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    snapshot_metadata = Column(JSON, nullable=True)
    
    # Relationships
    website = relationship("MonitoredWebsite", back_populates="snapshots")
    previous_snapshot = relationship("Snapshot", remote_side=[id], foreign_keys=[previous_snapshot_id])
    
    # Changes where this is the current snapshot
    changes_as_current = relationship(
        "Change",
        foreign_keys="Change.current_snapshot_id",
        back_populates="current_snapshot",
        cascade="all, delete-orphan"
    )
    
    # Changes where this is the previous snapshot
    changes_as_previous = relationship(
        "Change",
        foreign_keys="Change.previous_snapshot_id",
        back_populates="previous_snapshot",
        cascade="all, delete-orphan"
    )
    
    def __repr__(self):
        return f"<Snapshot(id={self.id}, website_id={self.website_id}, hash='{self.content_hash[:8]}...')>"
