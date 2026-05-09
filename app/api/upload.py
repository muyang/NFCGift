import os
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.user_upload import UserUpload
from app.schemas.upload import (
    UploadPresignRequest,
    UploadPresignResponse,
    UploadCompleteRequest,
    UploadResponse,
)
from app.services import upload_service
from app.config import settings

router = APIRouter(prefix="/api/upload", tags=["upload"])

os.makedirs(settings.upload_dir, exist_ok=True)


@router.post("/presign", response_model=UploadPresignResponse)
async def presign_upload(
    body: UploadPresignRequest,
    request: Request,
    user_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    base_url = str(request.base_url).rstrip("/") + "/"
    return await upload_service.create_upload(db, body.filename, body.type, user_id, base_url)


@router.put("/{upload_id}/file", status_code=200)
async def upload_file(upload_id: UUID, request: Request, db: AsyncSession = Depends(get_db)):
    upload = await db.get(UserUpload, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    filename = upload.file_url.rsplit("/", 1)[-1] if "/" in upload.file_url else f"{upload_id}.mp4"
    stored_path = os.path.join(settings.upload_dir, filename)
    body = await request.body()
    with open(stored_path, "wb") as f:
        f.write(body)
    return {"upload_id": str(upload_id), "status": "uploaded"}


@router.post("/{upload_id}/complete", response_model=UploadResponse)
async def complete_upload(upload_id: UUID, db: AsyncSession = Depends(get_db)):
    upload = await upload_service.complete_upload(db, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    return upload
