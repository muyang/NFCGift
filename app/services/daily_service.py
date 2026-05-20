import uuid
from datetime import date

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.daily_feed import DailyFeed
from app.models.content import Content
from app import cache


async def get_daily_content(db: AsyncSession) -> dict:
    today = date.today()
    cache_key = f"daily:{today.isoformat()}"

    cached = await cache.cache_get(cache_key)
    if cached:
        return cached

    result = await db.execute(
        select(DailyFeed).where(DailyFeed.date == today)
    )
    daily = result.scalar_one_or_none()

    content = None
    theme = ""
    if daily:
        theme = daily.theme
        content = await db.get(Content, daily.content_id)

    response = {
        "date": today.isoformat(),
        "theme": theme,
        "content": _content_dict(content) if content else None,
    }

    if content:
        await cache.cache_set(cache_key, response)

    return response


async def set_daily_feed(
    db: AsyncSession, feed_date: date, content_id: uuid.UUID, theme: str = "",
    target_tags: str = "",
) -> DailyFeed:
    result = await db.execute(
        select(DailyFeed).where(DailyFeed.date == feed_date)
    )
    feed = result.scalar_one_or_none()

    if feed:
        feed.content_id = content_id
        feed.theme = theme
        feed.target_tags = target_tags or None
    else:
        feed = DailyFeed(date=feed_date, content_id=content_id, theme=theme, target_tags=target_tags or None)
        db.add(feed)

    await db.commit()
    await db.refresh(feed)
    await cache.cache_delete(f"daily:{feed_date.isoformat()}")
    await cache.cache_delete_pattern("nfc:*")
    return feed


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
