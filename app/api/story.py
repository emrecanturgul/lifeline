import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm import LLMGateway, get_llm
from app.core.db import get_session
from app.schemas.analysis import MasteryRead
from app.schemas.story import (
    ChapterRead,
    ChoiceIn,
    LearnerMessageIn,
    ProgressRead,
    SceneCreate,
    SceneRead,
)
from app.services import analysis as analysis_service
from app.services import story as story_service

router = APIRouter(tags=["story"])

Session = Annotated[AsyncSession, Depends(get_session)]
LLM = Annotated[LLMGateway, Depends(get_llm)]


@router.get("/chapters")
async def list_chapters(session: Session) -> list[ChapterRead]:
    return await story_service.list_chapters(session)


@router.post("/scenes", status_code=status.HTTP_201_CREATED)
async def start_scene(data: SceneCreate, session: Session, llm: LLM) -> SceneRead:
    return await story_service.start_scene(session, llm, data.profile_id, data.chapter_id)


@router.get("/scenes/{scene_id}")
async def get_scene(scene_id: uuid.UUID, session: Session) -> SceneRead:
    return await story_service.get_scene(session, scene_id)


@router.post("/scenes/{scene_id}/messages")
async def send_message(
    scene_id: uuid.UUID, data: LearnerMessageIn, session: Session, llm: LLM
) -> SceneRead:
    return await story_service.send_message(session, llm, scene_id, data.content)


@router.post("/scenes/{scene_id}/choice")
async def make_choice(scene_id: uuid.UUID, data: ChoiceIn, session: Session, llm: LLM) -> SceneRead:
    return await story_service.make_choice(session, llm, scene_id, data.intent)


@router.get("/profiles/{profile_id}/mastery")
async def get_mastery(profile_id: uuid.UUID, session: Session) -> list[MasteryRead]:
    return await analysis_service.get_mastery(session, profile_id)


@router.get("/profiles/{profile_id}/progress")
async def get_progress(profile_id: uuid.UUID, session: Session) -> ProgressRead:
    return await story_service.get_progress(session, profile_id)
