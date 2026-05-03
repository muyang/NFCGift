import uuid
from typing import Optional, List

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.nfc_tag import NFCTag
from app.models.content import Content
from app.models.product import Product
from app.models.template import Template
from app.models.pair import NFCPair


async def get_stats(db: AsyncSession) -> dict:
    tables = [User, NFCTag, Content, Product, NFCPair]
    counts = {}
    for model_cls in tables:
        result = await db.execute(select(func.count()).select_from(model_cls))
        counts[model_cls.__tablename__] = result.scalar() or 0

    return {
        "total_users": counts["users"],
        "total_nfc_tags": counts["nfc_tags"],
        "total_contents": counts["contents"],
        "total_products": counts["products"],
        "total_pairs": counts["nfc_pairs"],
        "today_scans": 0,
    }


# --- Products ---
async def list_products(db: AsyncSession) -> List[Product]:
    result = await db.execute(select(Product).order_by(Product.created_at.desc()))
    return list(result.scalars().all())


async def create_product(db: AsyncSession, data: dict) -> Product:
    product = Product(**data)
    db.add(product)
    await db.commit()
    await db.refresh(product)
    return product


async def update_product(db: AsyncSession, product_id: uuid.UUID, data: dict) -> Optional[Product]:
    product = await db.get(Product, product_id)
    if not product:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(product, key, value)
    await db.commit()
    await db.refresh(product)
    return product


async def delete_product(db: AsyncSession, product_id: uuid.UUID) -> bool:
    product = await db.get(Product, product_id)
    if not product:
        return False
    await db.delete(product)
    await db.commit()
    return True


# --- Templates ---
async def list_templates(db: AsyncSession) -> List[Template]:
    result = await db.execute(select(Template).order_by(Template.created_at.desc()))
    return list(result.scalars().all())


async def create_template(db: AsyncSession, data: dict) -> Template:
    tpl = Template(**data)
    db.add(tpl)
    await db.commit()
    await db.refresh(tpl)
    return tpl


async def update_template(db: AsyncSession, tpl_id: uuid.UUID, data: dict) -> Optional[Template]:
    tpl = await db.get(Template, tpl_id)
    if not tpl:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(tpl, key, value)
    await db.commit()
    await db.refresh(tpl)
    return tpl


async def delete_template(db: AsyncSession, tpl_id: uuid.UUID) -> bool:
    tpl = await db.get(Template, tpl_id)
    if not tpl:
        return False
    await db.delete(tpl)
    await db.commit()
    return True


# --- Users ---
async def list_users(db: AsyncSession, limit: int = 50, offset: int = 0) -> List[User]:
    result = await db.execute(
        select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)
    )
    return list(result.scalars().all())
