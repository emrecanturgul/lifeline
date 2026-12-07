from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.curriculum import Chapter, Pattern


async def list_chapters(session: AsyncSession) -> list[Chapter]:
    result = await session.execute(select(Chapter).order_by(Chapter.order_no))
    return list(result.scalars())


async def get_chapter(session: AsyncSession, chapter_id: int) -> Chapter | None:
    return await session.get(Chapter, chapter_id)


async def all_patterns(session: AsyncSession) -> list[Pattern]:
    result = await session.execute(select(Pattern).order_by(Pattern.id))
    return list(result.scalars())


async def upsert_patterns(session: AsyncSession, rows: list[dict[str, Any]]) -> dict[str, int]:
    """Insert or update patterns by `code`. Returns {code: id}."""
    stmt = insert(Pattern).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Pattern.code],
        set_={c: stmt.excluded[c] for c in ("title", "level", "description", "examples")},
    ).returning(Pattern.code, Pattern.id)
    result = await session.execute(stmt)
    return {code: id_ for code, id_ in result.all()}


async def upsert_chapters(session: AsyncSession, rows: list[dict[str, Any]]) -> int:
    """Insert or update chapters by `order_no`. Returns the number of rows written."""
    stmt = insert(Chapter).values(rows)
    stmt = stmt.on_conflict_do_update(
        index_elements=[Chapter.order_no],
        set_={
            c: stmt.excluded[c]
            for c in ("level", "title", "situation", "target_pattern_ids", "skeleton", "status")
        },
    )
    result = await session.execute(stmt)
    return result.rowcount
