import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm.types import LLMUsage
from app.models.story import Message, Scene


async def create_scene(session: AsyncSession, **data: Any) -> Scene:
    scene = Scene(**data)
    session.add(scene)
    await session.flush()
    return scene


async def get_scene(session: AsyncSession, scene_id: uuid.UUID) -> Scene | None:
    return await session.get(Scene, scene_id)


async def add_message(
    session: AsyncSession,
    scene_id: uuid.UUID,
    role: str,
    content: str,
    usage: LLMUsage | None = None,
) -> Message:
    message = Message(scene_id=scene_id, role=role, content=content)
    if usage is not None:
        message.tokens_in = usage.tokens_in
        message.tokens_out = usage.tokens_out
        message.cost_usd = usage.cost_usd
    session.add(message)
    await session.flush()
    await session.refresh(message)
    return message


async def add_usage(session: AsyncSession, message: Message, usage: LLMUsage) -> None:
    """Add extra llm cost (e.g. the analysis of a learner message) to an existing row."""
    message.tokens_in += usage.tokens_in
    message.tokens_out += usage.tokens_out
    message.cost_usd += usage.cost_usd
    await session.flush()


async def list_messages(session: AsyncSession, scene_id: uuid.UUID) -> list[Message]:
    result = await session.execute(
        select(Message).where(Message.scene_id == scene_id).order_by(Message.id)
    )
    return list(result.scalars())


async def scene_cost(session: AsyncSession, scene_id: uuid.UUID) -> Decimal:
    result = await session.execute(
        select(func.coalesce(func.sum(Message.cost_usd), 0)).where(Message.scene_id == scene_id)
    )
    return Decimal(result.scalar_one())


async def finished_chapter_ids(session: AsyncSession, profile_id: uuid.UUID) -> set[int]:
    result = await session.execute(
        select(Scene.chapter_id).where(Scene.profile_id == profile_id, Scene.status == "finished")
    )
    return set(result.scalars())


async def active_scene_id(session: AsyncSession, profile_id: uuid.UUID) -> uuid.UUID | None:
    """The most recent unfinished scene of a learner, if any."""
    result = await session.execute(
        select(Scene.id)
        .where(Scene.profile_id == profile_id, Scene.status == "active")
        .order_by(Scene.started_at.desc())
        .limit(1)
    )
    return result.scalar_one_or_none()
