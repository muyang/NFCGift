import uuid
import os
from typing import Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user_upload import UserUpload
from app.config import settings


async def create_upload(
    db: AsyncSession, filename: str, type: str, user_id: Optional[uuid.UUID] = None,
    base_url: str = "",
) -> dict:
    upload_id = uuid.uuid4()
    ext = filename.rsplit(".", 1)[-1] if "." in filename else "mp4"
    stored_name = f"{upload_id}.{ext}"
    cdn = base_url or settings.cdn_base_url
    file_url = f"{cdn}uploads/{stored_name}"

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


async def list_user_files(db: AsyncSession, user_id: uuid.UUID) -> list:
    from sqlalchemy import select
    result = await db.execute(
        select(UserUpload).where(UserUpload.user_id == user_id).order_by(UserUpload.created_at.desc())
    )
    return list(result.scalars().all())


async def delete_user_file(db: AsyncSession, file_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    upload = await db.get(UserUpload, file_id)
    if not upload or upload.user_id != user_id:
        return False
    # Delete physical file
    try:
        stored_name = upload.file_url.rsplit("/", 1)[-1] if "/" in upload.file_url else ""
        if stored_name:
            file_path = os.path.join(settings.upload_dir, stored_name)
            if os.path.exists(file_path):
                os.remove(file_path)
    except Exception:
        pass
    await db.delete(upload)
    await db.commit()
    return True


async def create_text_content(db: AsyncSession, title: str, body: str, user_id: uuid.UUID, base_url: str = "") -> dict:
    import uuid as _uuid
    cid = _uuid.uuid4()
    html = f"<!DOCTYPE html><html lang=\"zh-CN\"><head><meta charset=\"UTF-8\"><meta name=\"viewport\" content=\"width=device-width,initial-scale=1.0\"><title>{title or '文字内容'}</title><style>body{{font-family:-apple-system,sans-serif;max-width:680px;margin:0 auto;padding:20px;background:#0a0a0a;color:#fff;line-height:1.8}}h1{{font-size:22px}}p{{font-size:16px}}</style></head><body><h1>{title or ''}</h1><p>{body}</p></body></html>"

    os.makedirs(settings.upload_dir, exist_ok=True)
    stored_name = f"{cid}.html"
    file_path = os.path.join(settings.upload_dir, stored_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)

    cdn = base_url or settings.cdn_base_url
    content_url = f"{cdn}uploads/{stored_name}"

    from app.models.content import Content
    content = Content(
        id=cid, type="text", title=title, content_url=content_url,
        body=body, created_by=user_id
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)
    return {
        "id": str(content.id), "type": content.type, "title": content.title,
        "content_url": content.content_url, "category": content.category,
        "is_official": content.is_official, "created_at": content.created_at.isoformat(),
    }
