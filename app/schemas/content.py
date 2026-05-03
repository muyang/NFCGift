from typing import Optional
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel


class ContentCreateRequest(BaseModel):
    type: str = "video"
    title: str = ""
    cover_url: str = ""
    content_url: str = ""
    category: str = ""
    is_official: bool = False


class ContentResponse(BaseModel):
    id: UUID
    type: str
    title: str
    cover_url: str
    content_url: str
    category: str
    is_official: bool
    created_at: datetime

    model_config = {"from_attributes": True}


class DailyFeedResponse(BaseModel):
    date: str
    theme: str
    content: Optional[ContentResponse] = None
