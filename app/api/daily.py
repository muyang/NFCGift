from datetime import date
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.content import DailyFeedResponse
from app.services import daily_service

router = APIRouter(prefix="/api/daily", tags=["daily"])


@router.get("", response_model=DailyFeedResponse)
async def get_daily(db: AsyncSession = Depends(get_db)):
    return await daily_service.get_daily_content(db)


@router.post("/set")
async def set_daily(
    feed_date: date,
    content_id: UUID,
    theme: str = "",
    db: AsyncSession = Depends(get_db),
):
    feed = await daily_service.set_daily_feed(db, feed_date, content_id, theme)
    return {"id": str(feed.id), "date": feed.date.isoformat(), "theme": feed.theme}
