import uuid
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, StringConstraints

ShortText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Interest = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=40)]


class ProfileCreate(BaseModel):
    """'build your life' onboarding input."""

    display_name: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)
    ]
    city: ShortText
    occupation: ShortText
    living_situation: ShortText = Field(examples=["lives alone in a small flat"])
    interests: list[Interest] = Field(default_factory=list, max_length=8)
    goal: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class ProfileRead(ProfileCreate):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    level: str
    created_at: datetime
