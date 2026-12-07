import uuid

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.analysis import MessageAnalysis, PatternMastery
from app.models.curriculum import Pattern
from app.models.story import Message
from app.schemas.analysis import AnalysisOut


async def save_analysis(session: AsyncSession, message_id: int, out: AnalysisOut) -> None:
    session.add(
        MessageAnalysis(
            message_id=message_id,
            patterns_used=[p.model_dump() for p in out.patterns_used],
            errors=[e.model_dump() for e in out.errors],
            error_types=sorted({e.type for e in out.errors}),
        )
    )
    await session.flush()


async def record_pattern_result(
    session: AsyncSession, profile_id: uuid.UUID, pattern_id: int, correct: bool
) -> None:
    """attempts+1, correct+(0|1), score = (correct+1)/(attempts+2) (laplace smoothing)."""
    hit = 1 if correct else 0
    stmt = insert(PatternMastery).values(
        profile_id=profile_id,
        pattern_id=pattern_id,
        attempts=1,
        correct=hit,
        score=(hit + 1) / 3,
        last_seen_at=func.now(),
    )
    table = PatternMastery.__table__.c
    stmt = stmt.on_conflict_do_update(
        index_elements=[table.profile_id, table.pattern_id],
        set_={
            "attempts": table.attempts + 1,
            "correct": table.correct + hit,
            "score": (table.correct + hit + 1.0) / (table.attempts + 3.0),
            "last_seen_at": func.now(),
        },
    )
    await session.execute(stmt)


async def list_mastery(
    session: AsyncSession, profile_id: uuid.UUID
) -> list[tuple[Pattern, PatternMastery | None]]:
    """Every pattern, with the learner's mastery row if they have one."""
    result = await session.execute(
        select(Pattern, PatternMastery)
        .outerjoin(
            PatternMastery,
            (PatternMastery.pattern_id == Pattern.id) & (PatternMastery.profile_id == profile_id),
        )
        .order_by(Pattern.id)
    )
    return [(p, m) for p, m in result.all()]


async def analyses_for_scene(session: AsyncSession, scene_id: uuid.UUID) -> list[MessageAnalysis]:
    result = await session.execute(
        select(MessageAnalysis)
        .join(Message, Message.id == MessageAnalysis.message_id)
        .where(Message.scene_id == scene_id)
        .order_by(MessageAnalysis.id)
    )
    return list(result.scalars())
