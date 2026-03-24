"""Website schemas."""
from pydantic import BaseModel, HttpUrl, Field
from datetime import datetime
from typing import Optional


class WebsiteCreate(BaseModel):
    """Schema for creating a new monitored website."""
    url: HttpUrl
    monitoring_interval: int = Field(ge=60, description="Monitoring interval in seconds (minimum 60)")


class WebsiteUpdate(BaseModel):
    """Schema for updating a monitored website."""
    monitoring_interval: Optional[int] = Field(None, ge=60)
    is_active: Optional[bool] = None


class WebsiteResponse(BaseModel):
    """Schema for website response."""
    id: int
    url: str
    monitoring_interval: int
    is_active: bool
    created_at: datetime
    last_checked_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class WebsiteList(BaseModel):
    """Schema for list of websites."""
    websites: list[WebsiteResponse]
    total: int
