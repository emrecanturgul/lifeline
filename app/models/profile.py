import uuid
from datetime import datetime

from sqlalchemy import DateTime, String, Text, func
from sqlalchemy.dialects.postgresql import ARRAY
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base


class Profile(Base):
    """The learner's life profile. (demo: no auth yet; later id = auth.users.id)"""

    __tablename__ = "profiles"

    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    display_name: Mapped[str] = mapped_column(String(80))
    city: Mapped[str] = mapped_column(String(80))
    occupation: Mapped[str] = mapped_column(String(120))
    living_situation: Mapped[str] = mapped_column(String(120))
    interests: Mapped[list[str]] = mapped_column(ARRAY(Text), default=list)
    goal: Mapped[str] = mapped_column(Text)
    level: Mapped[str] = mapped_column(String(4), default="b1", server_default="b1")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
