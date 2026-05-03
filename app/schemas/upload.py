from typing import Optional
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel


class UploadPresignRequest(BaseModel):
    filename: str
    type: str = "video"


class UploadPresignResponse(BaseModel):
    upload_url: str
    upload_id: UUID
    file_url: str


class UploadCompleteRequest(BaseModel):
    upload_id: UUID


class UploadResponse(BaseModel):
    id: UUID
    user_id: Optional[UUID] = None
    file_url: str
    type: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}
