from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.admin import (
    AdminStatsResponse, ProductCreateRequest, ProductUpdateRequest,
    ProductResponse, TemplateCreateRequest, TemplateResponse,
    AdminUserResponse,
    NFCChipCreateRequest, NFCChipBatchRequest, NFCChipUpdateRequest,
    NFCChipResponse, URLRouteCreateRequest, URLRouteUpdateRequest,
    URLRouteResponse, AdminPairResponse,
    ContentUpdateRequest, AdminContentResponse,
)
from app.services import admin_service, daily_service

router = APIRouter(prefix="/api/admin", tags=["admin"])


# --- Stats ---
@router.get("/stats", response_model=AdminStatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)):
    return await admin_service.get_stats(db)


# --- Products ---
@router.get("/products", response_model=list[ProductResponse])
async def list_products(db: AsyncSession = Depends(get_db)):
    return await admin_service.list_products(db)


@router.post("/products", response_model=ProductResponse, status_code=201)
async def create_product(body: ProductCreateRequest, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_product(db, body.model_dump())


@router.put("/products/{product_id}", response_model=ProductResponse)
async def update_product(
    product_id: UUID,
    body: ProductUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    product = await admin_service.update_product(
        db, product_id, body.model_dump(exclude_none=True)
    )
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.delete("/products/{product_id}")
async def delete_product(product_id: UUID, db: AsyncSession = Depends(get_db)):
    ok = await admin_service.delete_product(db, product_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Product not found")
    return {"status": "deleted"}


# --- Templates ---
@router.get("/templates", response_model=list[TemplateResponse])
async def list_templates(db: AsyncSession = Depends(get_db)):
    return await admin_service.list_templates(db)


@router.post("/templates", response_model=TemplateResponse, status_code=201)
async def create_template(body: TemplateCreateRequest, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_template(db, body.model_dump())


@router.put("/templates/{tpl_id}", response_model=TemplateResponse)
async def update_template(
    tpl_id: UUID,
    body: TemplateCreateRequest,
    db: AsyncSession = Depends(get_db),
):
    tpl = await admin_service.update_template(db, tpl_id, body.model_dump(exclude_none=True))
    if not tpl:
        raise HTTPException(status_code=404, detail="Template not found")
    return tpl


@router.delete("/templates/{tpl_id}")
async def delete_template(tpl_id: UUID, db: AsyncSession = Depends(get_db)):
    ok = await admin_service.delete_template(db, tpl_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Template not found")
    return {"status": "deleted"}


# --- Users ---
@router.get("/users", response_model=list[AdminUserResponse])
async def list_users(
    limit: int = Query(50),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    return await admin_service.list_users(db, limit, offset)


# --- NFC Chips ---
@router.get("/chips", response_model=list[NFCChipResponse])
async def list_chips(
    status: Optional[str] = None,
    product_id: Optional[UUID] = None,
    batch_id: Optional[str] = None,
    limit: int = Query(100),
    offset: int = Query(0),
    db: AsyncSession = Depends(get_db),
):
    return await admin_service.list_chips(db, status, product_id, batch_id, limit, offset)


@router.post("/chips", response_model=NFCChipResponse, status_code=201)
async def create_chip(body: NFCChipCreateRequest, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_chip(db, body.model_dump())


@router.post("/chips/batch")
async def batch_create_chips(body: NFCChipBatchRequest, db: AsyncSession = Depends(get_db)):
    chips = await admin_service.batch_create_chips(
        db, body.id_prefix, body.count, body.batch_id, body.product_id
    )
    return {"created": len(chips)}


@router.put("/chips/{chip_id}", response_model=NFCChipResponse)
async def update_chip(
    chip_id: str, body: NFCChipUpdateRequest, db: AsyncSession = Depends(get_db)
):
    chip = await admin_service.update_chip(db, chip_id, body.model_dump(exclude_none=True))
    if not chip:
        raise HTTPException(status_code=404, detail="Chip not found")
    return chip


@router.delete("/chips/{chip_id}")
async def delete_chip(chip_id: str, db: AsyncSession = Depends(get_db)):
    ok = await admin_service.delete_chip(db, chip_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Chip not found")
    return {"status": "deleted"}


# --- URL Routes ---
@router.get("/routes", response_model=list[URLRouteResponse])
async def list_routes(db: AsyncSession = Depends(get_db)):
    return await admin_service.list_routes(db)


@router.post("/routes", response_model=URLRouteResponse, status_code=201)
async def create_route(body: URLRouteCreateRequest, db: AsyncSession = Depends(get_db)):
    return await admin_service.create_route(db, body.model_dump())


@router.put("/routes/{route_id}", response_model=URLRouteResponse)
async def update_route(
    route_id: UUID, body: URLRouteUpdateRequest, db: AsyncSession = Depends(get_db)
):
    route = await admin_service.update_route(db, route_id, body.model_dump(exclude_none=True))
    if not route:
        raise HTTPException(status_code=404, detail="Route not found")
    return route


@router.delete("/routes/{route_id}")
async def delete_route(route_id: UUID, db: AsyncSession = Depends(get_db)):
    ok = await admin_service.delete_route(db, route_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Route not found")
    return {"status": "deleted"}


# --- Admin Pairs ---
@router.get("/pairs", response_model=list[AdminPairResponse])
async def list_pairs(db: AsyncSession = Depends(get_db)):
    return await admin_service.list_pairs(db)


@router.delete("/pairs/{pair_id}")
async def delete_pair(pair_id: UUID, db: AsyncSession = Depends(get_db)):
    ok = await admin_service.delete_pair(db, pair_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Pair not found")
    return {"status": "deleted"}


# --- Contents ---
@router.get("/contents", response_model=list[AdminContentResponse])
async def list_contents(
    type: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    db: AsyncSession = Depends(get_db),
):
    return await admin_service.list_all_contents(db, limit, offset, type, category)


@router.put("/contents/{content_id}", response_model=AdminContentResponse)
async def update_content(
    content_id: UUID,
    body: ContentUpdateRequest,
    db: AsyncSession = Depends(get_db),
):
    content = await admin_service.update_content(
        db, content_id, body.model_dump(exclude_none=True)
    )
    if not content:
        raise HTTPException(status_code=404, detail="Content not found")
    return content


@router.delete("/contents/{content_id}")
async def delete_content(content_id: UUID, db: AsyncSession = Depends(get_db)):
    ok = await admin_service.delete_content(db, content_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Content not found")
    return {"status": "deleted"}


# --- Daily Feed ---
@router.post("/daily")
async def set_daily(
    date: str,
    content_id: UUID,
    theme: str = "",
    target_tags: str = "",
    db: AsyncSession = Depends(get_db),
):
    from datetime import date as date_type
    feed_date = date_type.fromisoformat(date)
    feed = await daily_service.set_daily_feed(db, feed_date, content_id, theme, target_tags)
    return {"id": str(feed.id), "date": feed.date.isoformat(), "theme": feed.theme}
