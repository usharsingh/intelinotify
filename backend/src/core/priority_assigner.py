"""
Priority Assignment Module for assigning priority levels to changes.
Maps ML classification confidence to priority levels (HIGH, MEDIUM, LOW).
"""
from enum import Enum
from dataclasses import dataclass
from typing import Optional, Dict, Any
import logging

from .ml_classifier import ClassificationResult

logger = logging.getLogger(__name__)


class PriorityLevel(str, Enum):
    """Priority levels for changes."""
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"


@dataclass
class PriorityRules:
    """Rules for assigning priority levels."""
    high_threshold: float = 0.8  # confidence >= this → HIGH
    medium_threshold: float = 0.5  # confidence >= this → MEDIUM
    # confidence < medium_threshold → LOW
    
    def validate(self) -> bool:
        """Validate that thresholds are in correct order."""
        return (
            0.0 <= self.medium_threshold <= self.high_threshold <= 1.0
        )


@dataclass
class Priority:
    """Priority assignment result."""
    level: PriorityLevel
    score: float  # Confidence score from classification


class PriorityAssigner:
    """
    Assigns priority levels based on ML classification results and business rules.
    
    Maps confidence scores to priority levels:
    - HIGH: confidence >= high_threshold (default 0.8)
    - MEDIUM: confidence >= medium_threshold (default 0.5)
    - LOW: confidence < medium_threshold
    """
    
    def __init__(self, rules: Optional[PriorityRules] = None):
        """
        Initialize Priority Assigner.
        
        Args:
            rules: Priority assignment rules (uses defaults if not provided)
        """
        self.rules = rules or PriorityRules()
        
        if not self.rules.validate():
            raise ValueError(
                f"Invalid priority rules: medium_threshold ({self.rules.medium_threshold}) "
                f"must be <= high_threshold ({self.rules.high_threshold})"
            )
        
        logger.info(
            f"Priority Assigner initialized with thresholds: "
            f"HIGH>={self.rules.high_threshold}, MEDIUM>={self.rules.medium_threshold}"
        )
    
    def assign_priority(
        self,
        classification: ClassificationResult,
        rules: Optional[PriorityRules] = None
    ) -> Priority:
        """
        Assign priority level based on classification result.
        
        Args:
            classification: ML classification result
            rules: Optional custom rules (uses instance rules if not provided)
        
        Returns:
            Priority with level and score
        """
        # Use provided rules or instance rules
        active_rules = rules or self.rules
        
        # Get confidence score
        confidence = classification.confidence
        
        # Determine priority level based on thresholds
        if confidence >= active_rules.high_threshold:
            level = PriorityLevel.HIGH
        elif confidence >= active_rules.medium_threshold:
            level = PriorityLevel.MEDIUM
        else:
            level = PriorityLevel.LOW
        
        priority = Priority(level=level, score=confidence)
        
        logger.debug(
            f"Assigned priority {level.value} (confidence={confidence:.3f}, "
            f"is_important={classification.is_important})"
        )
        
        return priority
    
    def update_rules(self, rules: PriorityRules) -> None:
        """
        Update priority assignment rules.
        
        Args:
            rules: New priority rules
        
        Raises:
            ValueError: If rules are invalid
        """
        if not rules.validate():
            raise ValueError(
                f"Invalid priority rules: medium_threshold ({rules.medium_threshold}) "
                f"must be <= high_threshold ({rules.high_threshold})"
            )
        
        self.rules = rules
        logger.info(
            f"Priority rules updated: HIGH>={rules.high_threshold}, "
            f"MEDIUM>={rules.medium_threshold}"
        )
    
    def get_rules(self) -> PriorityRules:
        """Get current priority rules."""
        return self.rules
    
    def priority_to_dict(self, priority: Priority) -> Dict[str, Any]:
        """
        Convert Priority to dictionary for storage.
        
        Args:
            priority: Priority object
        
        Returns:
            Dictionary representation
        """
        return {
            "level": priority.level.value,
            "score": priority.score
        }
