from typing import Optional
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel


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


class NFCResolveResponse(BaseModel):
    nfc_id: str
    mode: str
    content: Optional[ContentResponse] = None
    uid: Optional[str] = None
    url: Optional[str] = None


class NFCBindRequest(BaseModel):
    nfc_id: str
    mode: str = "gift"
    content_id: Optional[UUID] = None
    url: Optional[str] = None


class NFCBindResponse(BaseModel):
    id: UUID
    nfc_id: str
    mode: str
    content_id: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}
