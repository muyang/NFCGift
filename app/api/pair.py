from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.pair import (
    PairCreateRequest, PairPushRequest, PairResponse, PairMessageResponse,
)
from app.services import pair_service

router = APIRouter(prefix="/api/pair", tags=["pair"])


@router.post("/create", response_model=PairResponse, status_code=201)
async def create_pair(body: PairCreateRequest, db: AsyncSession = Depends(get_db)):
    pair = await pair_service.create_pair(
        db, body.nfc_id_a, body.nfc_id_b, body.user_a_id, body.user_b_id
    )
    return pair


@router.post("/{pair_id}/push")
async def push_to_pair(
    pair_id: UUID,
    body: PairPushRequest,
    db: AsyncSession = Depends(get_db),
):
    try:
        msg = await pair_service.push_to_pair(
            db, pair_id, body.from_user_id, body.content_id, body.to_nfc_id
        )
        return {
            "id": str(msg.id),
            "to_nfc_id": msg.to_nfc_id,
            "status": "sent",
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.get("/{pair_id}/messages")
async def get_messages(
    pair_id: UUID,
    limit: int = Query(20),
    db: AsyncSession = Depends(get_db),
):
    return await pair_service.get_pair_messages(db, pair_id, limit)


@router.get("/my/pairs")
async def my_pairs(user_id: UUID, db: AsyncSession = Depends(get_db)):
    pairs = await pair_service.get_user_pairs(db, user_id)
    return pairs
