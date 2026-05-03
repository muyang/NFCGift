import uuid
from typing import Optional, List

from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.pair import NFCPair, PairMessage
from app.models.content import Content
from app.models.nfc_tag import NFCTag
from app.models.nfc_binding import NFCBinding


async def create_pair(
    db: AsyncSession,
    nfc_id_a: str,
    nfc_id_b: str,
    user_a_id: Optional[uuid.UUID] = None,
    user_b_id: Optional[uuid.UUID] = None,
) -> NFCPair:
    for nfc_id in [nfc_id_a, nfc_id_b]:
        tag = await db.get(NFCTag, nfc_id)
        if not tag:
            tag = NFCTag(id=nfc_id, status="bound")
            db.add(tag)
        else:
            tag.status = "bound"

    pair = NFCPair(
        tag_a_id=nfc_id_a,
        tag_b_id=nfc_id_b,
        user_a_id=user_a_id,
        user_b_id=user_b_id,
    )
    db.add(pair)
    await db.commit()
    await db.refresh(pair)
    return pair


async def push_to_pair(
    db: AsyncSession,
    pair_id: uuid.UUID,
    from_user_id: Optional[uuid.UUID],
    content_id: uuid.UUID,
    to_nfc_id: str = "",
) -> PairMessage:
    pair = await db.get(NFCPair, pair_id)
    if not pair:
        raise ValueError("Pair not found")

    # Determine target: use explicit to_nfc_id if provided, otherwise auto-detect
    if not to_nfc_id:
        to_nfc_id = pair.tag_b_id if str(from_user_id) == str(pair.user_a_id) else pair.tag_a_id

    # Validate target is part of this pair
    if to_nfc_id not in (pair.tag_a_id, pair.tag_b_id):
        raise ValueError(f"NFC tag {to_nfc_id} is not in this pair")

    msg = PairMessage(
        pair_id=pair_id,
        from_user_id=from_user_id,
        to_nfc_id=to_nfc_id,
        content_id=content_id,
    )
    db.add(msg)
    await db.commit()
    await db.refresh(msg)

    from app import cache
    await cache.cache_delete(f"nfc:{to_nfc_id}")
    return msg


async def get_pair_messages(
    db: AsyncSession, pair_id: uuid.UUID, limit: int = 20
) -> List[dict]:
    result = await db.execute(
        select(PairMessage)
        .where(PairMessage.pair_id == pair_id)
        .order_by(desc(PairMessage.created_at))
        .limit(limit)
    )
    messages = result.scalars().all()

    output = []
    for msg in messages:
        content = await db.get(Content, msg.content_id)
        output.append({
            "id": str(msg.id),
            "pair_id": str(msg.pair_id),
            "from_user_id": str(msg.from_user_id) if msg.from_user_id else None,
            "to_nfc_id": msg.to_nfc_id,
            "content_id": str(msg.content_id),
            "is_read": msg.is_read,
            "created_at": msg.created_at.isoformat(),
            "content": _content_dict(content) if content else None,
        })
    return output


async def get_user_pairs(db: AsyncSession, user_id: uuid.UUID) -> List[NFCPair]:
    result = await db.execute(
        select(NFCPair).where(
            (NFCPair.user_a_id == user_id) | (NFCPair.user_b_id == user_id)
        )
    )
    return list(result.scalars().all())


async def get_latest_pair_message(db: AsyncSession, nfc_id: str) -> Optional[dict]:
    """Get the latest unread message sent to this NFC tag in a pair."""
    result = await db.execute(
        select(PairMessage)
        .where(PairMessage.to_nfc_id == nfc_id)
        .order_by(desc(PairMessage.created_at))
        .limit(1)
    )
    msg = result.scalar_one_or_none()
    if not msg:
        return None

    content = await db.get(Content, msg.content_id)
    if content:
        return _content_dict(content)
    return None


def _content_dict(content: Content) -> dict:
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
