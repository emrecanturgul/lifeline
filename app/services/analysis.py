import json
import uuid

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm import LLMGateway
from app.ai.llm.types import LLMStructured
from app.ai.prompts.loader import load_prompt
from app.models.curriculum import Pattern
from app.repositories import analysis as analysis_repo
from app.repositories import curriculum as curriculum_repo
from app.schemas.analysis import AnalysisOut, MasteryRead, SceneFeedback
from app.schemas.curriculum import ChapterSkeleton


def pattern_catalog(patterns: list[Pattern]) -> str:
    return "\n".join(f"- {p.code}: {p.title}. {p.description}" for p in patterns)


async def analyze_message(
    llm: LLMGateway, patterns: list[Pattern], previous_line: str, learner_text: str
) -> LLMStructured[AnalysisOut]:
    """Cheap-model structured analysis of one learner message (runs beside the character)."""
    system = load_prompt(
        "analyzer", 1, catalog=pattern_catalog(patterns), previous_line=previous_line or "(none)"
    )
    return await llm.structured(
        "analysis", system, [{"role": "user", "content": learner_text}], AnalysisOut
    )


async def store_analysis(
    session: AsyncSession,
    profile_id: uuid.UUID,
    message_id: int,
    out: AnalysisOut,
    patterns: list[Pattern],
) -> None:
    """Save the analysis and update the pattern map. Unknown pattern codes are dropped."""
    by_code = {p.code: p.id for p in patterns}
    out = out.model_copy(
        update={"patterns_used": [u for u in out.patterns_used if u.code in by_code]}
    )
    await analysis_repo.save_analysis(session, message_id, out)
    for use in out.patterns_used:
        await analysis_repo.record_pattern_result(
            session, profile_id, by_code[use.code], use.correct
        )


async def get_mastery(session: AsyncSession, profile_id: uuid.UUID) -> list[MasteryRead]:
    rows = await analysis_repo.list_mastery(session, profile_id)
    return [
        MasteryRead(
            code=p.code,
            title=p.title,
            score=round(m.score, 3) if m else 0.0,
            attempts=m.attempts if m else 0,
            correct=m.correct if m else 0,
        )
        for p, m in rows
    ]


async def make_feedback(
    session: AsyncSession,
    llm: LLMGateway,
    scene_id: uuid.UUID,
    skeleton: ChapterSkeleton,
    choice: str | None,
    learner_lines: list[str],
) -> LLMStructured[SceneFeedback]:
    analyses = await analysis_repo.analyses_for_scene(session, scene_id)
    summary = [{"patterns_used": a.patterns_used, "errors": a.errors} for a in analyses]
    system = load_prompt(
        "feedback",
        1,
        title=skeleton.title,
        goal=skeleton.learner_goal,
        criteria="; ".join(skeleton.success_criteria),
        choice=choice or "(none)",
        learner_lines="\n".join(f"- {line}" for line in learner_lines) or "(nothing)",
        analysis=json.dumps(summary, ensure_ascii=False),
    )
    return await llm.structured(
        "feedback", system, [{"role": "user", "content": "Write the feedback."}], SceneFeedback
    )


async def load_patterns(session: AsyncSession) -> list[Pattern]:
    return await curriculum_repo.all_patterns(session)
