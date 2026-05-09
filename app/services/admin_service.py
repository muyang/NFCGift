import uuid
from typing import Optional, List

from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.user import User
from app.models.nfc_tag import NFCTag
from app.models.content import Content
from app.models.product import Product
from app.models.template import Template
from app.models.pair import NFCPair, PairMessage
from app.models.url_route import URLRoute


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


# --- NFC Chips ---
async def list_chips(
    db: AsyncSession,
    status: Optional[str] = None,
    product_id: Optional[uuid.UUID] = None,
    batch_id: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
) -> List[NFCTag]:
    query = select(NFCTag)
    if status:
        query = query.where(NFCTag.status == status)
    if product_id:
        query = query.where(NFCTag.product_id == product_id)
    if batch_id:
        query = query.where(NFCTag.batch_id == batch_id)
    query = query.order_by(NFCTag.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def create_chip(db: AsyncSession, data: dict) -> NFCTag:
    chip = NFCTag(**data)
    db.add(chip)
    await db.commit()
    await db.refresh(chip)
    return chip


async def batch_create_chips(
    db: AsyncSession, id_prefix: str, count: int, batch_id: Optional[str] = None,
    product_id: Optional[uuid.UUID] = None,
) -> List[NFCTag]:
    chips = []
    for i in range(count):
        chip_id = f"{id_prefix}_{i:04d}"
        chip = NFCTag(
            id=chip_id,
            status="in_stock",
            batch_id=batch_id,
            product_id=product_id,
        )
        db.add(chip)
        chips.append(chip)
    await db.commit()
    return chips


async def update_chip(db: AsyncSession, chip_id: str, data: dict) -> Optional[NFCTag]:
    chip = await db.get(NFCTag, chip_id)
    if not chip:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(chip, key, value)
    await db.commit()
    await db.refresh(chip)
    return chip


async def delete_chip(db: AsyncSession, chip_id: str) -> bool:
    chip = await db.get(NFCTag, chip_id)
    if not chip:
        return False
    await db.delete(chip)
    await db.commit()
    return True


# --- URL Routes ---
async def list_routes(db: AsyncSession) -> List[URLRoute]:
    result = await db.execute(select(URLRoute).order_by(URLRoute.created_at.desc()))
    return list(result.scalars().all())


async def create_route(db: AsyncSession, data: dict) -> URLRoute:
    route = URLRoute(**data)
    db.add(route)
    await db.commit()
    await db.refresh(route)
    return route


async def update_route(db: AsyncSession, route_id: uuid.UUID, data: dict) -> Optional[URLRoute]:
    route = await db.get(URLRoute, route_id)
    if not route:
        return None
    for key, value in data.items():
        if value is not None:
            setattr(route, key, value)
    await db.commit()
    await db.refresh(route)
    return route


async def delete_route(db: AsyncSession, route_id: uuid.UUID) -> bool:
    route = await db.get(URLRoute, route_id)
    if not route:
        return False
    await db.delete(route)
    await db.commit()
    return True


# --- Admin Pairs ---
async def list_pairs(db: AsyncSession) -> List[dict]:
    result = await db.execute(
        select(NFCPair).order_by(NFCPair.created_at.desc()).limit(100)
    )
    pairs = result.scalars().all()
    output = []
    for p in pairs:
        msg_count_result = await db.execute(
            select(func.count()).select_from(PairMessage).where(
                PairMessage.pair_id == p.id
            )
        )
        msg_count = msg_count_result.scalar() or 0
        output.append({
            "id": p.id,
            "tag_a_id": p.tag_a_id,
            "tag_b_id": p.tag_b_id,
            "user_a_id": p.user_a_id,
            "user_b_id": p.user_b_id,
            "message_count": msg_count,
            "created_at": p.created_at,
        })
    return output


async def delete_pair(db: AsyncSession, pair_id: uuid.UUID) -> bool:
    pair = await db.get(NFCPair, pair_id)
    if not pair:
        return False
    # Also delete related messages
    await db.execute(
        select(PairMessage).where(PairMessage.pair_id == pair_id)
    )
    msgs_result = await db.execute(
        select(PairMessage).where(PairMessage.pair_id == pair_id)
    )
    for msg in msgs_result.scalars().all():
        await db.delete(msg)
    await db.delete(pair)
    await db.commit()
    return True


# --- Contents ---
from app.services.content_service import update_content as _cs_update_content, delete_content as _cs_delete_content


async def list_all_contents(
    db: AsyncSession,
    limit: int = 50,
    offset: int = 0,
    type: Optional[str] = None,
    category: Optional[str] = None,
) -> List[Content]:
    query = select(Content)
    if type:
        query = query.where(Content.type == type)
    if category:
        query = query.where(Content.category == category)
    query = query.order_by(Content.created_at.desc()).offset(offset).limit(limit)
    result = await db.execute(query)
    return list(result.scalars().all())


async def update_content(db: AsyncSession, content_id: uuid.UUID, data: dict) -> Optional[Content]:
    return await _cs_update_content(db, content_id, data)


async def delete_content(db: AsyncSession, content_id: uuid.UUID) -> bool:
    return await _cs_delete_content(db, content_id)
