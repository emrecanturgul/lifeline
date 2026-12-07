import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.schemas.profile import ProfileCreate, ProfileRead
from app.services import profile as profile_service

router = APIRouter(prefix="/profiles", tags=["profiles"])

Session = Annotated[AsyncSession, Depends(get_session)]


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_profile(data: ProfileCreate, session: Session) -> ProfileRead:
    profile = await profile_service.create_profile(session, data)
    return ProfileRead.model_validate(profile)


@router.get("/{profile_id}")
async def get_profile(profile_id: uuid.UUID, session: Session) -> ProfileRead:
    profile = await profile_service.get_profile(session, profile_id)
    return ProfileRead.model_validate(profile)
