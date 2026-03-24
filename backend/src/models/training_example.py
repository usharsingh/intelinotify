"""Training example model for ML classifier."""
from sqlalchemy import Column, Integer, String, Boolean, DateTime, ForeignKey, Text
from sqlalchemy.sql import func
from .base import Base


class TrainingExample(Base):
    """Training example for ML model."""
    __tablename__ = "training_examples"
    
    id = Column(Integer, primary_key=True, index=True)
    change_id = Column(Integer, ForeignKey("changes.id"), nullable=False)
    is_important = Column(Boolean, nullable=False)
    feedback_notes = Column(Text, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    def __repr__(self):
        return f"<TrainingExample(id={self.id}, change_id={self.change_id}, is_important={self.is_important})>"
