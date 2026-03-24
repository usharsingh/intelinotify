"""Feature Vector model."""
from sqlalchemy import Column, Integer, Float, ARRAY, String, ForeignKey, JSON
from sqlalchemy.orm import relationship
from .base import Base


class FeatureVector(Base):
    """Model for extracted features from changes."""
    
    __tablename__ = "feature_vectors"
    
    id = Column(Integer, primary_key=True, index=True)
    change_id = Column(Integer, ForeignKey("changes.id", ondelete="CASCADE"), nullable=False, unique=True, index=True)
    similarity_score = Column(Float, nullable=True)
    keyword_matches = Column(ARRAY(String), nullable=True)
    change_length = Column(Integer, nullable=True)
    position_ratio = Column(Float, nullable=True)
    features = Column(JSON, nullable=True)  # Extensible for additional features
    
    # Relationships
    change = relationship("Change", back_populates="feature_vector")
    classification = relationship("Classification", back_populates="feature_vector", uselist=False, cascade="all, delete-orphan")
    training_examples = relationship("TrainingExample", back_populates="feature_vector", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<FeatureVector(id={self.id}, change_id={self.change_id}, similarity={self.similarity_score})>"
