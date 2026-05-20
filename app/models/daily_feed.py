import uuid
from datetime import date as date_type

from typing import Optional

from sqlalchemy import String, Date, ForeignKey, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class DailyFeed(Base):
    __tablename__ = "daily_feed"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    date: Mapped[date_type] = mapped_column(Date, unique=True)
    content_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("contents.id")
    )
    theme: Mapped[str] = mapped_column(String(64), default="")
    target_tags: Mapped[Optional[str]] = mapped_column(Text, nullable=True, default=None)
