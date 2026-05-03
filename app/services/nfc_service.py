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

    tag = await db.get(NFCTag, nfc_id)
    if not tag:
        return {"nfc_id": nfc_id, "mode": "unknown", "content": None}

    binding_result = await db.execute(
        select(NFCBinding).where(NFCBinding.nfc_id == nfc_id)
    )
    binding = binding_result.scalar_one_or_none()

    if not binding:
        return {"nfc_id": nfc_id, "mode": "unbound", "content": None}

    if binding.mode == "daily":
        today = date.today()
        daily_result = await db.execute(
            select(DailyFeed).where(DailyFeed.date == today)
        )
        daily = daily_result.scalar_one_or_none()
        content = None
        if daily:
            content = await db.get(Content, daily.content_id)
        result = {
            "nfc_id": nfc_id,
            "mode": "daily",
            "content": _content_to_dict(content) if content else None,
        }
        await cache.cache_set(f"nfc:{nfc_id}", result, ttl=30)
    else:
        # Check for pair message first (partner push takes priority)
        pair_content = await get_latest_pair_message(db, nfc_id)
        content = None
        effective_mode = binding.mode
        if pair_content:
            effective_mode = "pair"
            result = {
                "nfc_id": nfc_id,
                "mode": effective_mode,
                "content": pair_content,
            }
        elif binding.content_id:
            content = await db.get(Content, binding.content_id)
            result = {
                "nfc_id": nfc_id,
                "mode": effective_mode,
                "content": _content_to_dict(content) if content else None,
            }
        else:
            result = {
                "nfc_id": nfc_id,
                "mode": effective_mode,
                "content": None,
            }
        await cache.cache_set(f"nfc:{nfc_id}", result)

    return result


async def bind_nfc(
    db: AsyncSession, nfc_id: str, mode: str, content_id: uuid.UUID, user_id: Optional[uuid.UUID] = None
) -> NFCBinding:
    tag = await db.get(NFCTag, nfc_id)
    if not tag:
        tag = NFCTag(id=nfc_id, status="bound")
        db.add(tag)
    else:
        tag.status = "bound"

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
    await db.refresh(binding)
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
