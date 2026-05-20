import uuid
from typing import Optional
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.nfc_tag import NFCTag
from app.models.nfc_binding import NFCBinding
from app.models.content import Content
from app.models.daily_feed import DailyFeed
from app import cache
from app.services.pair_service import get_latest_pair_message


async def resolve_nfc(db: AsyncSession, nfc_id: str) -> dict:
    cached = await cache.cache_get(f"nfc:{nfc_id}")
    if cached:
        return cached

    # Try exact ID match first, then UID match
    tag = await db.get(NFCTag, nfc_id)
    if not tag:
        uid_result = await db.execute(
            select(NFCTag).where(NFCTag.uid == nfc_id)
        )
        tag = uid_result.scalar_one_or_none()
    if not tag:
        return {"nfc_id": nfc_id, "mode": "unknown", "content": None, "uid": None, "url": None}

    nfc_id = tag.id  # Use canonical ID after UID lookup
    binding_result = await db.execute(
        select(NFCBinding).where(NFCBinding.nfc_id == nfc_id)
    )
    binding = binding_result.scalar_one_or_none()

    if not binding:
        return {
            "nfc_id": nfc_id, "mode": "unbound", "content": None,
            "uid": tag.uid, "url": tag.url,
        }

    if binding.mode == "daily":
        today = date.today()
        daily_result = await db.execute(
            select(DailyFeed).where(DailyFeed.date == today)
        )
        daily = daily_result.scalar_one_or_none()
        content = None
        if daily:
            if daily.target_tags:
                targeted_ids = [t.strip() for t in daily.target_tags.split(",") if t.strip()]
                if nfc_id not in targeted_ids:
                    content = None  # 该标签不在目标列表
                else:
                    content = await db.get(Content, daily.content_id)
            else:
                content = await db.get(Content, daily.content_id)
        result = {
            "nfc_id": nfc_id,
            "uid": tag.uid,
            "url": tag.url,
            "mode": "daily",
            "content": _content_to_dict(content) if content else None,
        }
        await cache.cache_set(f"nfc:{nfc_id}", result, ttl=30)
    else:
        pair_content = await get_latest_pair_message(db, nfc_id)
        content = None
        effective_mode = binding.mode
        if pair_content:
            effective_mode = "pair"
            result = {
                "nfc_id": nfc_id,
                "uid": tag.uid,
                "url": tag.url,
                "mode": effective_mode,
                "content": pair_content,
            }
        elif binding.content_id:
            content = await db.get(Content, binding.content_id)
            result = {
                "nfc_id": nfc_id,
                "uid": tag.uid,
                "url": tag.url,
                "mode": effective_mode,
                "content": _content_to_dict(content) if content else None,
            }
        else:
            result = {
                "nfc_id": nfc_id,
                "uid": tag.uid,
                "url": tag.url,
                "mode": effective_mode,
                "content": None,
            }
        await cache.cache_set(f"nfc:{nfc_id}", result)

    return result


async def bind_nfc(
    db: AsyncSession, nfc_id: str, mode: str, content_id: Optional[uuid.UUID] = None,
    url: Optional[str] = None, user_id: Optional[uuid.UUID] = None
) -> NFCBinding:
    if not content_id and not url and mode != "daily":
        raise ValueError("Either content_id or url must be provided")

    tag = await db.get(NFCTag, nfc_id)
    if not tag:
        tag = NFCTag(id=nfc_id, status="bound")
        db.add(tag)
    else:
        tag.status = "bound"

    # If url is provided, create a URL-type content record
    if url and not content_id:
        url_content = Content(
            type="url",
            title=url,
            content_url=url,
            created_by=user_id,
        )
        db.add(url_content)
        await db.flush()
        content_id = url_content.id

    # Update tag's url field if provided
    if url:
        tag.url = url

    binding_result = await db.execute(
        select(NFCBinding).where(NFCBinding.nfc_id == nfc_id)
    )
    binding = binding_result.scalar_one_or_none()

    if binding:
        binding.mode = mode
        binding.content_id = content_id
    else:
        binding = NFCBinding(
            nfc_id=nfc_id, mode=mode, content_id=content_id, user_id=user_id
        )
        db.add(binding)

    await db.commit()
    await cache.cache_delete(f"nfc:{nfc_id}")
    return binding


def _content_to_dict(content: Content) -> dict:
    return {
        "id": str(content.id),
        "type": content.type,
        "title": content.title,
        "cover_url": content.cover_url,
        "content_url": content.content_url,
        "category": content.category,
        "is_official": content.is_official,
        "created_at": content.created_at.isoformat() if content.created_at else None,
    }
