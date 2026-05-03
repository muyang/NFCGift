import os
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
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
async def presign_upload(body: UploadPresignRequest, db: AsyncSession = Depends(get_db)):
    return await upload_service.create_upload(db, body.filename, body.type)


@router.put("/{upload_id}/file", status_code=200)
async def upload_file(upload_id: UUID, file: UploadFile = File(...)):
    ext = file.filename.rsplit(".", 1)[-1] if file.filename and "." in file.filename else "mp4"
    stored_path = os.path.join(settings.upload_dir, f"{upload_id}.{ext}")
    with open(stored_path, "wb") as f:
        content = await file.read()
        f.write(content)
    return {"upload_id": str(upload_id), "status": "uploaded"}


@router.post("/{upload_id}/complete", response_model=UploadResponse)
async def complete_upload(upload_id: UUID, db: AsyncSession = Depends(get_db)):
    upload = await upload_service.complete_upload(db, upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    return upload
