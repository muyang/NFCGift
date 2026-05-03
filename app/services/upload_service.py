import uuid
import os
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_upload import UserUpload
from app.config import settings


async def create_upload(
    db: AsyncSession, filename: str, type: str, user_id: Optional[uuid.UUID] = None
) -> dict:
    upload_id = uuid.uuid4()
    ext = filename.rsplit(".", 1)[-1] if "." in filename else "mp4"
    stored_name = f"{upload_id}.{ext}"
    file_url = f"{settings.cdn_base_url}/uploads/{stored_name}"

    upload_url = f"/api/upload/{upload_id}/file"

    record = UserUpload(
        id=upload_id,
        user_id=user_id,
        file_url=file_url,
        type=type,
        status="ready",
    )
    db.add(record)
    await db.commit()

    return {
        "upload_id": str(upload_id),
        "upload_url": upload_url,
        "file_url": file_url,
    }


async def complete_upload(db: AsyncSession, upload_id: uuid.UUID) -> Optional[UserUpload]:
    upload = await db.get(UserUpload, upload_id)
    if upload:
        upload.status = "ready"
        await db.commit()
        await db.refresh(upload)
    return upload
