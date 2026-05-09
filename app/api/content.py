from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.content import ContentCreateRequest, ContentResponse
from app.services import content_service

router = APIRouter(prefix="/api/contents", tags=["contents"])


@router.post("", response_model=ContentResponse, status_code=201)
async def create_content(
    body: ContentCreateRequest,
    user_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    content = await content_service.create_content(
        db,
        type=body.type,
        title=body.title,
        cover_url=body.cover_url,
        content_url=body.content_url,
        category=body.category,
        is_official=body.is_official,
        created_by=user_id,
    )
    return content


@router.get("", response_model=list[ContentResponse])
async def list_contents(
    type: str = Query(None),
    category: str = Query(None),
    limit: int = Query(20, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await content_service.list_contents(db, type, category, limit, offset)


@router.get("/{content_id}", response_model=ContentResponse)
async def get_content(content_id: UUID, db: AsyncSession = Depends(get_db)):
    content = await content_service.get_content(db, content_id)
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    return content
