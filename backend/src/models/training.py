"""Training Example model."""
from sqlalchemy import Column, Integer, Boolean, String, DateTime, ForeignKey
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from .base import Base


class TrainingExample(Base):
    """Model for ML training data."""
    
    __tablename__ = "training_examples"
    
    id = Column(Integer, primary_key=True, index=True)
    feature_vector_id = Column(Integer, ForeignKey("feature_vectors.id", ondelete="CASCADE"), nullable=False)
    label = Column(Boolean, nullable=False, index=True)  # True = important, False = not important
    source = Column(String(50), nullable=True)  # 'user_feedback', 'initial_training'
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    feature_vector = relationship("FeatureVector", back_populates="training_examples")
    
    def __repr__(self):
        return f"<TrainingExample(id={self.id}, label={self.label}, source='{self.source}')>"
