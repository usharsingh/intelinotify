"""Snapshot schemas."""
from pydantic import BaseModel
from datetime import datetime
from typing import Optional, List


class SnapshotResponse(BaseModel):
    """Schema for snapshot response."""
    id: int
    website_id: int
    content_hash: str
    created_at: datetime
    previous_snapshot_id: Optional[int]
    
    class Config:
        from_attributes = True


class SnapshotDetail(BaseModel):
    """Schema for detailed snapshot with content."""
    id: int
    website_id: int
    content: str
    content_hash: str
    created_at: datetime
    previous_snapshot_id: Optional[int]
    metadata: Optional[dict]
    
    class Config:
        from_attributes = True


class SnapshotList(BaseModel):
    """Schema for list of snapshots."""
    snapshots: List[SnapshotResponse]
    total: int
