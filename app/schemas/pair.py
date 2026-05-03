from typing import Optional
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel

from app.schemas.content import ContentResponse


class PairCreateRequest(BaseModel):
    nfc_id_a: str
    nfc_id_b: str
    user_a_id: Optional[UUID] = None
    user_b_id: Optional[UUID] = None


class PairPushRequest(BaseModel):
    from_user_id: Optional[UUID] = None
    to_nfc_id: str = ""
    content_id: UUID


class PairMessageResponse(BaseModel):
    id: UUID
    pair_id: UUID
    from_user_id: Optional[UUID] = None
    to_nfc_id: str
    content_id: UUID
    is_read: bool
    created_at: datetime
    content: Optional[ContentResponse] = None

    model_config = {"from_attributes": True}


class PairResponse(BaseModel):
    id: UUID
    tag_a_id: str
    tag_b_id: str
    user_a_id: Optional[UUID] = None
    user_b_id: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}
