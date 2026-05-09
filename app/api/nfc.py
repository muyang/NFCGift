from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from typing import Optional
from uuid import UUID

from app.database import get_db
from app.schemas.nfc import NFCResolveResponse, NFCBindRequest, NFCBindResponse
from app.services import nfc_service

router = APIRouter(prefix="/api/nfc", tags=["nfc"])


@router.get("/{nfc_id}", response_model=NFCResolveResponse)
async def get_nfc_content(nfc_id: str, db: AsyncSession = Depends(get_db)):
    result = await nfc_service.resolve_nfc(db, nfc_id)
    if result["mode"] == "unknown":
        raise HTTPException(status_code=404, detail="NFC tag not found")
    return result


@router.post("/bind", response_model=NFCBindResponse, status_code=201)
async def bind_nfc_tag(
    body: NFCBindRequest,
    user_id: Optional[UUID] = Query(None),
    db: AsyncSession = Depends(get_db),
):
    binding = await nfc_service.bind_nfc(
        db, body.nfc_id, body.mode, body.content_id, body.url, user_id
    )
    return binding
