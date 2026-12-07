from typing import Any

from sqlalchemy import Float, Integer, String, Text
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Pattern(Base):
    """A language pattern taught by the hidden curriculum, e.g. `used to + v1`."""

    __tablename__ = "patterns"

    id: Mapped[int] = mapped_column(primary_key=True)
    code: Mapped[str] = mapped_column(String(64), unique=True)
    title: Mapped[str] = mapped_column(String(120))
    level: Mapped[str] = mapped_column(String(4))
    description: Mapped[str] = mapped_column(Text)
    examples: Mapped[dict[str, Any]] = mapped_column(JSONB)


class Chapter(Base):
    """A life-independent chapter skeleton: target patterns + situation + choice point."""

    __tablename__ = "chapters"

    id: Mapped[int] = mapped_column(primary_key=True)
    order_no: Mapped[int] = mapped_column(Integer, unique=True)
    level: Mapped[str] = mapped_column(String(4))
    title: Mapped[str] = mapped_column(String(120))
    situation: Mapped[str] = mapped_column(Text)
    target_pattern_ids: Mapped[list[int]] = mapped_column(ARRAY(Integer))
    skeleton: Mapped[dict[str, Any]] = mapped_column(JSONB)
    quality_score: Mapped[float | None] = mapped_column(Float)
    status: Mapped[str] = mapped_column(String(20), default="ready", server_default="ready")
