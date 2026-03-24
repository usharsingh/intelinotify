"""Change schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class ChangeResponse(BaseModel):
    """Schema for change response."""
    id: int
    current_snapshot_id: int
    previous_snapshot_id: int
    change_type: str
    old_sentence: Optional[str]
    new_sentence: Optional[str]
    position: Optional[int]
    created_at: datetime
    priority_level: Optional[str] = None
    confidence: Optional[float] = None
    
    class Config:
        from_attributes = True


class ChangeDetail(BaseModel):
    """Schema for detailed change with features."""
    id: int
    current_snapshot_id: int
    previous_snapshot_id: int
    change_type: str
    old_sentence: Optional[str]
    new_sentence: Optional[str]
    position: Optional[int]
    created_at: datetime
    similarity_score: Optional[float]
    keyword_matches: Optional[List[str]]
    change_length: Optional[int]
    position_ratio: Optional[float]
    priority_level: Optional[str]
    confidence: Optional[float]
    is_important: Optional[bool]
    
    class Config:
        from_attributes = True


class ChangeList(BaseModel):
    """Schema for list of changes."""
    changes: List[ChangeResponse]
    total: int
