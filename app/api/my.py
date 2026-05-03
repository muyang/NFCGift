from uuid import UUID

from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.content import Content
from app.models.nfc_binding import NFCBinding
from app.services import content_service, pair_service

router = APIRouter(prefix="/api/my", tags=["my"])


@router.get("/contents")
async def my_contents(
    user_id: UUID,
    limit: int = Query(20),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Content)
        .where(Content.created_by == user_id)
        .order_by(Content.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(result.scalars().all())


@router.get("/bindings")
async def my_bindings(
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(NFCBinding).where(NFCBinding.user_id == user_id)
    )
    return list(result.scalars().all())


@router.get("/pairs")
async def my_pairs(user_id: UUID, db: AsyncSession = Depends(get_db)):
    return await pair_service.get_user_pairs(db, user_id)


@router.get("/stats")
async def my_stats(user_id: UUID, db: AsyncSession = Depends(get_db)):
    contents_result = await db.execute(
        select(Content).where(Content.created_by == user_id)
    )
    bindings_result = await db.execute(
        select(NFCBinding).where(NFCBinding.user_id == user_id)
    )
    pairs = await pair_service.get_user_pairs(db, user_id)

    return {
        "total_contents": len(list(contents_result.scalars().all())),
        "total_bindings": len(list(bindings_result.scalars().all())),
        "total_pairs": len(pairs),
    }
