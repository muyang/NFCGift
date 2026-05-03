import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.content import Content


async def create_content(
    db: AsyncSession,
    type: str,
    title: str,
    cover_url: str,
    content_url: str,
    category: str,
    is_official: bool,
    created_by: Optional[uuid.UUID] = None,
) -> Content:
    content = Content(
        type=type,
        title=title,
        cover_url=cover_url,
        content_url=content_url,
        category=category,
        is_official=is_official,
        created_by=created_by,
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)
    return content


async def list_contents(
    db: AsyncSession, type: str = None, category: str = None, limit: int = 20, offset: int = 0
) -> List[Content]:
    query = select(Content)
    if type:
        query = query.where(Content.type == type)
    if category:
        query = query.where(Content.category == category)
    query = query.order_by(Content.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def get_content(db: AsyncSession, content_id: uuid.UUID) -> Optional[Content]:
    return await db.get(Content, content_id)
