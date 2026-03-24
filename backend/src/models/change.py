"""Change model."""
from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base


class Change(Base):
    """Model for detected changes between snapshots."""
    
    __tablename__ = "changes"
    
    id = Column(Integer, primary_key=True, index=True)
    current_snapshot_id = Column(Integer, ForeignKey("snapshots.id", ondelete="CASCADE"), nullable=False, index=True)
    previous_snapshot_id = Column(Integer, ForeignKey("snapshots.id", ondelete="CASCADE"), nullable=False)
    change_type = Column(String(20), nullable=False)  # ADDED, REMOVED, MODIFIED
    old_sentence = Column(Text, nullable=True)
    new_sentence = Column(Text, nullable=True)
    position = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    current_snapshot = relationship("Snapshot", foreign_keys=[current_snapshot_id], back_populates="changes_as_current")
    previous_snapshot = relationship("Snapshot", foreign_keys=[previous_snapshot_id], back_populates="changes_as_previous")
    feature_vector = relationship("FeatureVector", back_populates="change", uselist=False, cascade="all, delete-orphan")
    notifications = relationship("Notification", back_populates="change", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Change(id={self.id}, type='{self.change_type}', position={self.position})>"
