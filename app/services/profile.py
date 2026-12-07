import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.errors import NotFoundError
from app.models.profile import Profile
from app.repositories import profile as profile_repo
from app.schemas.profile import ProfileCreate


async def create_profile(session: AsyncSession, data: ProfileCreate) -> Profile:
    profile = await profile_repo.create(session, data.model_dump())
    await session.commit()
    return profile


async def get_profile(session: AsyncSession, profile_id: uuid.UUID) -> Profile:
    profile = await profile_repo.get(session, profile_id)
    if profile is None:
        raise NotFoundError("profile", profile_id)
    return profile
