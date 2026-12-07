import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.profile import Profile


async def create(session: AsyncSession, data: dict[str, Any]) -> Profile:
    profile = Profile(**data)
    session.add(profile)
    await session.flush()
    await session.refresh(profile)
    return profile


async def get(session: AsyncSession, profile_id: uuid.UUID) -> Profile | None:
    return await session.get(Profile, profile_id)
