import os
from typing import Optional
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, Request
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.database import get_db
from app.models.content import Content
from app.models.nfc_binding import NFCBinding
from app.models.user import User
from app.models.user_upload import UserUpload
from app.services import content_service, nfc_service, pair_service, upload_service
from app.schemas.admin import UserCreateRequest, UserResponse, MyFileResponse, TextContentRequest, PostcardSaveRequest

router = APIRouter(prefix="/api/my", tags=["my"])


# --- User ---
@router.post("/users", response_model=UserResponse)
async def create_user(body: UserCreateRequest, db: AsyncSession = Depends(get_db)):
    # Return existing user if email matches
    if body.email:
        result = await db.execute(select(User).where(User.email == body.email))
        existing = result.scalar_one_or_none()
        if existing:
            return existing

    user = User(email=body.email)
    db.add(user)
    await db.commit()
    await db.refresh(user)
    return user


# --- Contents ---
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


# --- Files ---
@router.get("/files", response_model=list[MyFileResponse])
async def list_files(user_id: UUID, db: AsyncSession = Depends(get_db)):
    return await upload_service.list_user_files(db, user_id)


@router.post("/files", response_model=MyFileResponse)
async def upload_file(
    user_id: UUID,
    request: Request,
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
):
    # Determine type from content_type
    content_type = file.content_type or ""
    if "video" in content_type:
        ftype = "video"
    elif "image" in content_type:
        ftype = "image"
    else:
        ftype = "file"

    # Store file
    import uuid
    fid = uuid.uuid4()
    ext = file.filename.rsplit(".", 1)[-1] if file.filename and "." in file.filename else "bin"
    stored_name = f"{fid}.{ext}"

    from app.config import settings
    os.makedirs(settings.upload_dir, exist_ok=True)
    file_path = os.path.join(settings.upload_dir, stored_name)

    content_bytes = await file.read()
    with open(file_path, "wb") as f:
        f.write(content_bytes)

    base_url = str(request.base_url).rstrip("/") + "/"
    cdn = base_url or settings.cdn_base_url
    file_url = f"{cdn}uploads/{stored_name}"

    record = UserUpload(
        id=fid, user_id=user_id, file_url=file_url, type=ftype, status="ready"
    )
    db.add(record)
    await db.commit()
    await db.refresh(record)
    return record


@router.delete("/files/{file_id}")
async def delete_file(
    file_id: UUID,
    user_id: UUID,
    db: AsyncSession = Depends(get_db),
):
    ok = await upload_service.delete_user_file(db, file_id, user_id)
    if not ok:
        raise HTTPException(status_code=404, detail="File not found")
    return {"status": "deleted"}


# --- Push ---
@router.post("/push")
async def push_to_nfc(
    to_nfc_id: str = Form(...),
    user_id: UUID = Form(...),
    title: str = Form(""),
    file: UploadFile = File(...),
    request: Request = None,
    db: AsyncSession = Depends(get_db),
):
    from app.config import settings

    # 1. Store file
    import uuid as _uuid
    fid = _uuid.uuid4()
    ext = file.filename.rsplit(".", 1)[-1] if file.filename and "." in file.filename else "mp4"
    stored_name = f"{fid}.{ext}"

    os.makedirs(settings.upload_dir, exist_ok=True)
    file_path = os.path.join(settings.upload_dir, stored_name)
    content_bytes = await file.read()
    with open(file_path, "wb") as f:
        f.write(content_bytes)

    base_url = str(request.base_url).rstrip("/") + "/" if request else settings.cdn_base_url.rstrip("/") + "/"
    content_url = f"{base_url}uploads/{stored_name}"

    # 2. Create content record
    content_type = "video"
    if file.content_type and "image" in file.content_type:
        content_type = "image"

    content = await content_service.create_content(
        db, type=content_type, title=title, cover_url="", content_url=content_url,
        category="push", is_official=False, created_by=user_id,
    )

    # 3. Bind NFC tag to this content
    binding = await nfc_service.bind_nfc(
        db, nfc_id=to_nfc_id, mode="gift", content_id=content.id, user_id=user_id
    )

    return {
        "id": str(content.id),
        "title": content.title,
        "content_url": content.content_url,
        "to_nfc_id": to_nfc_id,
        "mode": binding.mode,
        "created_at": content.created_at.isoformat() if content.created_at else None,
    }


# --- Text Content ---
@router.post("/text")
async def create_text(
    body: TextContentRequest,
    request: Request,
    user_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    base_url = str(request.base_url).rstrip("/") + "/"
    return await upload_service.create_text_content(db, body.title, body.body, user_id, base_url)


# --- Materials ---

MATERIALS = {
    "backgrounds": [
        {"id": "bg-sakura", "name": "樱花粉", "css": "linear-gradient(135deg, #fce4ec, #f8bbd0)"},
        {"id": "bg-sky", "name": "天空蓝", "css": "linear-gradient(135deg, #e3f2fd, #90caf9)"},
        {"id": "bg-vintage", "name": "复古黄", "css": "linear-gradient(135deg, #fff8e1, #ffe082)"},
        {"id": "bg-mint", "name": "薄荷绿", "css": "linear-gradient(135deg, #e8f5e9, #a5d6a7)"},
        {"id": "bg-lavender", "name": "薰衣草紫", "css": "linear-gradient(135deg, #f3e5f5, #ce93d8)"},
        {"id": "bg-white", "name": "经典白", "css": "linear-gradient(135deg, #ffffff, #f5f5f5)"},
    ],
    "stamps": [
        {"id": "stamp-red", "name": "经典红邮票", "color": "#d32f2f", "text": "NFC POST"},
        {"id": "stamp-blue", "name": "航空蓝邮票", "color": "#1565c0", "text": "AIR MAIL"},
        {"id": "stamp-gold", "name": "金色纪念", "color": "#f57f17", "text": "MEMORIAL"},
    ],
    "postmarks": [
        {"id": "pm-std", "name": "标准邮戳", "color": "#333", "text": "NFC GIFT · 2026"},
        {"id": "pm-red", "name": "纪念邮戳", "color": "#c62828", "text": "SPECIAL · 2026"},
        {"id": "pm-blue", "name": "航空邮戳", "color": "#0d47a1", "text": "AIR MAIL · 2026"},
    ],
    "stickers": [
        {"id": "st-rose", "emoji": "🌹", "name": "玫瑰"},
        {"id": "st-heart", "emoji": "💝", "name": "爱心"},
        {"id": "st-cake", "emoji": "🎂", "name": "蛋糕"},
        {"id": "st-party", "emoji": "🎉", "name": "庆祝"},
        {"id": "st-xmas", "emoji": "🎄", "name": "圣诞"},
        {"id": "st-star", "emoji": "🌟", "name": "星星"},
        {"id": "st-sparkle", "emoji": "💖", "name": "闪光"},
        {"id": "st-rainbow", "emoji": "🌈", "name": "彩虹"},
        {"id": "st-butterfly", "emoji": "🦋", "name": "蝴蝶"},
        {"id": "st-flower", "emoji": "🌸", "name": "花朵"},
        {"id": "st-clover", "emoji": "🍀", "name": "四叶草"},
        {"id": "st-gift", "emoji": "🎁", "name": "礼物"},
    ],
    "fonts": [
        {"id": "font-sans", "name": "无衬线", "css": "sans-serif"},
        {"id": "font-serif", "name": "衬线体", "css": "Georgia, serif"},
        {"id": "font-script", "name": "手写体", "css": "'Brush Script MT', cursive"},
        {"id": "font-mono", "name": "等宽体", "css": "'Courier New', monospace"},
        {"id": "font-rounded", "name": "圆体", "css": "'Comic Sans MS', cursive"},
    ],
}


@router.get("/materials")
async def get_materials():
    return MATERIALS


# --- Postcard ---

@router.post("/postcard")
async def save_postcard(
    body: PostcardSaveRequest,
    request: Request,
    user_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    import uuid as _uuid
    from app.config import settings

    pid = _uuid.uuid4()
    base_url = str(request.base_url).rstrip("/") + "/"

    # Render HTML postcard
    elements_html = ""
    for el in body.elements:
        style = f"position:absolute;left:{el.x}px;top:{el.y}px;width:{el.width}px;height:{el.height}px;"
        if el.rotation:
            style += f"transform:rotate({el.rotation}deg);"

        if el.type == "stamp":
            color = el.style or "#d32f2f"
            text = el.content or "POST"
            elements_html += f"""<div style="{style}"><div style="border:3px dashed {color};padding:6px;text-align:center;font-size:10px;color:{color};border-radius:2px;background:#fff;"><div style="font-size:18px;">📮</div><div style="font-weight:bold;">{text}</div></div></div>"""
        elif el.type == "postmark":
            color = el.style or "#333"
            text = el.content or "NFC GIFT"
            elements_html += f"""<div style="{style}"><div style="border:3px solid {color};border-radius:50%;width:100%;height:100%;display:flex;align-items:center;justify-content:center;text-align:center;font-size:9px;color:{color};font-weight:bold;line-height:1.2;opacity:0.7;">{text.replace(chr(10), '<br>')}</div></div>"""
        elif el.type == "sticker":
            emoji = el.content or "💝"
            elements_html += f"""<div style="{style}font-size:{el.width}px;line-height:1;text-align:center;">{emoji}</div>"""
        elif el.type == "text":
            elements_html += f"""<div style="{style}color:{el.color};font-size:{el.fontSize}px;font-family:sans-serif;word-break:break-word;overflow:hidden;">{el.content}</div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>明信片</title>
<style>
*{{margin:0;padding:0;box-sizing:border-box}}
body{{display:flex;justify-content:center;align-items:center;min-height:100dvh;background:#1a1a1a;padding:16px}}
.card{{position:relative;width:430px;height:300px;background:{body.background};border-radius:8px;overflow:hidden;box-shadow:0 8px 32px rgba(0,0,0,0.3)}}
.msg{{position:absolute;left:50%;top:50%;transform:translate(-50%,-50%);text-align:center;font-size:22px;font-weight:bold;color:#555;font-family:Georgia,serif;max-width:80%}}
.author{{position:absolute;right:30px;bottom:20px;font-size:14px;color:#888;font-family:Georgia,serif}}
</style>
</head>
<body>
<div class="card">
{elements_html}
<div class="msg">{body.message}</div>
<div class="author">— {body.author}</div>
</div>
</body>
</html>"""

    os.makedirs(settings.upload_dir, exist_ok=True)
    stored_name = f"{pid}.html"
    file_path = os.path.join(settings.upload_dir, stored_name)
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(html)

    cdn = base_url or settings.cdn_base_url
    content_url = f"{cdn}uploads/{stored_name}"

    content = Content(
        id=pid, type="card", title=body.message[:60] or "明信片",
        content_url=content_url, body=html, created_by=user_id
    )
    db.add(content)
    await db.commit()
    await db.refresh(content)

    return {
        "id": str(content.id), "content_url": content.content_url,
        "type": content.type, "created_at": content.created_at.isoformat(),
    }


@router.get("/postcards")
async def list_postcards(
    user_id: UUID = Query(...),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Content)
        .where(Content.created_by == user_id, Content.type == "card")
        .order_by(Content.created_at.desc())
        .limit(20)
    )
    return [
        {"id": str(c.id), "content_url": c.content_url, "title": c.title, "created_at": c.created_at.isoformat()}
        for c in result.scalars().all()
    ]
