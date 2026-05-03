from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.admin import (
    AdminStatsResponse, ProductCreateRequest, ProductUpdateRequest,
    ProductResponse, TemplateCreateRequest, TemplateResponse,
    AdminUserResponse,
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


# --- Daily Feed ---
@router.post("/daily")
async def set_daily(
    date: str,
    content_id: UUID,
    theme: str = "",
    db: AsyncSession = Depends(get_db),
):
    from datetime import date as date_type
    feed_date = date_type.fromisoformat(date)
    feed = await daily_service.set_daily_feed(db, feed_date, content_id, theme)
    return {"id": str(feed.id), "date": feed.date.isoformat(), "theme": feed.theme}
