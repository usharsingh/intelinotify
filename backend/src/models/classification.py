"""Classification model."""
from sqlalchemy import Column, Integer, Boolean, Float, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base


class Classification(Base):
    """Model for ML classification results."""
    
    __tablename__ = "classifications"
    
    id = Column(Integer, primary_key=True, index=True)
    feature_vector_id = Column(Integer, ForeignKey("feature_vectors.id", ondelete="CASCADE"), nullable=False, unique=True)
    is_important = Column(Boolean, nullable=False)
    confidence = Column(Float, nullable=False)
    priority_level = Column(String(10), nullable=False, index=True)  # HIGH, MEDIUM, LOW
    classified_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    feature_vector = relationship("FeatureVector", back_populates="classification")
    
    def __repr__(self):
        return f"<Classification(id={self.id}, priority='{self.priority_level}', confidence={self.confidence})>"
