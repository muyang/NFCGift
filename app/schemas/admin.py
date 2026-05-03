from typing import Optional
from uuid import UUID
from datetime import datetime

from pydantic import BaseModel


# --- Product ---
class ProductCreateRequest(BaseModel):
    name: str
    sku: str
    price: int = 0
    stock: int = 0
    image_url: str = ""
    description: str = ""


class ProductUpdateRequest(BaseModel):
    name: Optional[str] = None
    price: Optional[int] = None
    stock: Optional[int] = None
    image_url: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class ProductResponse(BaseModel):
    id: UUID
    name: str
    sku: str
    price: int
    stock: int
    image_url: str
    description: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Template ---
class TemplateCreateRequest(BaseModel):
    name: str
    type: str = "card"
    category: str = "general"
    cover_url: str = ""
    content_structure: str = ""


class TemplateResponse(BaseModel):
    id: UUID
    name: str
    type: str
    category: str
    cover_url: str
    content_structure: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Stats ---
class AdminStatsResponse(BaseModel):
    total_users: int = 0
    total_nfc_tags: int = 0
    total_contents: int = 0
    total_products: int = 0
    total_pairs: int = 0
    today_scans: int = 0


# --- User (admin view) ---
class AdminUserResponse(BaseModel):
    id: UUID
    email: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}
