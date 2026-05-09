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


# --- NFC Chip ---
class NFCChipCreateRequest(BaseModel):
    id: str
    uid: Optional[str] = None
    url: Optional[str] = None
    product_id: Optional[UUID] = None
    batch_id: Optional[str] = None


class NFCChipBatchRequest(BaseModel):
    id_prefix: str
    count: int
    batch_id: Optional[str] = None
    product_id: Optional[UUID] = None


class NFCChipUpdateRequest(BaseModel):
    uid: Optional[str] = None
    url: Optional[str] = None
    status: Optional[str] = None
    product_id: Optional[UUID] = None
    batch_id: Optional[str] = None


class NFCChipResponse(BaseModel):
    id: str
    uid: Optional[str] = None
    url: Optional[str] = None
    status: str
    product_id: Optional[UUID] = None
    batch_id: Optional[str] = None
    activated_at: Optional[datetime] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- URL Route ---
class URLRouteCreateRequest(BaseModel):
    name: str
    pattern: str
    target_template: str = ""
    description: str = ""


class URLRouteUpdateRequest(BaseModel):
    name: Optional[str] = None
    pattern: Optional[str] = None
    target_template: Optional[str] = None
    description: Optional[str] = None
    is_active: Optional[bool] = None


class URLRouteResponse(BaseModel):
    id: UUID
    name: str
    pattern: str
    target_template: str
    description: str
    is_active: bool
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Admin Pair ---
class AdminPairResponse(BaseModel):
    id: UUID
    tag_a_id: str
    tag_b_id: str
    user_a_id: Optional[UUID] = None
    user_b_id: Optional[UUID] = None
    message_count: int = 0
    created_at: datetime

    model_config = {"from_attributes": True}


# --- Admin Content ---
class ContentUpdateRequest(BaseModel):
    type: Optional[str] = None
    title: Optional[str] = None
    cover_url: Optional[str] = None
    content_url: Optional[str] = None
    category: Optional[str] = None
    is_official: Optional[bool] = None
    body: Optional[str] = None


class AdminContentResponse(BaseModel):
    id: UUID
    type: str
    title: str
    cover_url: str
    content_url: str
    category: str
    is_official: bool
    body: Optional[str] = None
    created_by: Optional[UUID] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- User (my) ---

class UserCreateRequest(BaseModel):
    email: Optional[str] = None


class UserResponse(BaseModel):
    id: UUID
    email: Optional[str] = None
    created_at: datetime

    model_config = {"from_attributes": True}


# --- My Files ---

class MyFileResponse(BaseModel):
    id: UUID
    file_url: str
    type: str
    status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class TextContentRequest(BaseModel):
    title: str = ""
    body: str


# --- Postcard ---

class PostcardElement(BaseModel):
    type: str  # "stamp", "postmark", "sticker", "text"
    x: float
    y: float
    width: float = 80
    height: float = 80
    content: str = ""
    color: str = "#333"
    fontSize: int = 16
    rotation: float = 0
    style: str = ""  # stamp style, postmark style, etc.


class PostcardSaveRequest(BaseModel):
    background: str = "#ffffff"  # CSS background value (color or gradient)
    message: str = ""            # Main greeting text
    author: str = ""             # Sender name
    elements: list[PostcardElement] = []
