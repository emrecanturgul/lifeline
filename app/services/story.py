import asyncio
import json
import logging
import uuid
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from app.ai.llm import LLMGateway
from app.ai.llm.types import ChatMessage, LLMStructured
from app.ai.prompts.loader import load_prompt
from app.core.errors import ConflictError, NotFoundError
from app.models.curriculum import Chapter, Pattern
from app.models.profile import Profile
from app.models.story import Message, Scene
from app.repositories import analysis as analysis_repo
from app.repositories import curriculum as curriculum_repo
from app.repositories import story as story_repo
from app.schemas.analysis import AnalysisOut
from app.schemas.curriculum import ChapterSkeleton
from app.schemas.story import (
    ChapterRead,
    CharacterTurn,
    ChoiceRead,
    DressedChoice,
    DressedScene,
    MessageRead,
    ProgressRead,
    RecommendedRead,
    SceneRead,
    SceneState,
    WeakPattern,
)
from app.services import analysis as analysis_service
from app.services import profile as profile_service
from app.services.recommend import (
    ChapterTargets,
    PatternStat,
    Recommendation,
    recommend_chapter,
    weakest_patterns,
)
from app.services.scene_flow import apply_choice, apply_turn

logger = logging.getLogger(__name__)

# v2: explicit "who is who" rules (v1 mixed up roles after the invite choice)
CHARACTER_PROMPT_VERSION = 2


# ---------- chapters ----------


def chapter_read(chapter: Chapter) -> ChapterRead:
    skeleton = ChapterSkeleton.model_validate(chapter.skeleton)
    return ChapterRead(
        id=chapter.id,
        order_no=chapter.order_no,
        title=chapter.title,
        situation=chapter.situation,
        teaser=skeleton.teaser,
        target_patterns=skeleton.target_patterns,
    )


async def list_chapters(session: AsyncSession) -> list[ChapterRead]:
    return [chapter_read(c) for c in await curriculum_repo.list_chapters(session)]


async def _pick_chapter(
    session: AsyncSession, profile_id: uuid.UUID, chapter_id: int | None
) -> Chapter:
    if chapter_id is not None:
        chapter = await curriculum_repo.get_chapter(session, chapter_id)
        if chapter is None:
            raise NotFoundError("chapter", chapter_id)
        return chapter
    rec, chapters = await _recommend(session, profile_id)
    if rec is None:
        raise ConflictError("no chapters available")
    return next(c for c in chapters if c.id == rec.chapter_id)


# ---------- hidden curriculum ----------


async def _stats(session: AsyncSession, profile_id: uuid.UUID) -> list[PatternStat]:
    rows = await analysis_repo.list_mastery(session, profile_id)
    return [PatternStat(p.code, m.score, m.attempts) for p, m in rows if m is not None]


async def _recommend(
    session: AsyncSession, profile_id: uuid.UUID
) -> tuple[Recommendation | None, list[Chapter]]:
    chapters = await curriculum_repo.list_chapters(session)
    targets = [
        ChapterTargets(
            c.id, c.order_no, tuple(ChapterSkeleton.model_validate(c.skeleton).target_patterns)
        )
        for c in chapters
    ]
    finished = await story_repo.finished_chapter_ids(session, profile_id)
    stats = await _stats(session, profile_id)
    return recommend_chapter(targets, stats, finished), chapters


# ---------- dressing (d8) ----------


def _profile_text(profile: Profile) -> str:
    return json.dumps(
        {
            "name": profile.display_name,
            "city": profile.city,
            "occupation": profile.occupation,
            "living_situation": profile.living_situation,
            "interests": profile.interests,
            "goal": profile.goal,
            "level": profile.level,
        },
        ensure_ascii=False,
    )


def _target_patterns(
    skeleton: ChapterSkeleton, patterns: list[Pattern], extra_codes: list[str] | None = None
) -> list[Pattern]:
    by_code = {p.code: p for p in patterns}
    codes = list(skeleton.target_patterns)
    codes += [c for c in extra_codes or [] if c not in codes]
    return [by_code[c] for c in codes if c in by_code]


def _patterns_text(patterns: list[Pattern]) -> str:
    return "\n".join(f'- {p.title}: e.g. "{p.examples["correct"][0]}"' for p in patterns)


def _fix_choices(dressed: DressedScene, skeleton: ChapterSkeleton) -> DressedScene:
    """Quality gate: the dressed options must map 1:1 to the skeleton intents."""
    options = skeleton.choice_point.options
    labels = [o.label for o in dressed.choice_options]
    fixed = [
        DressedChoice(intent=o.intent, label=labels[i] if i < len(labels) else o.description)
        for i, o in enumerate(options)
    ]
    return dressed.model_copy(update={"choice_options": fixed})


async def dress_chapter(
    llm: LLMGateway, profile: Profile, skeleton: ChapterSkeleton, patterns: list[Pattern]
) -> LLMStructured[DressedScene]:
    system = load_prompt(
        "dressing",
        1,
        profile=_profile_text(profile),
        skeleton=skeleton.model_dump_json(indent=2),
        patterns=_patterns_text(_target_patterns(skeleton, patterns)),
    )
    result = await llm.structured(
        "dressing", system, [{"role": "user", "content": "Dress this chapter."}], DressedScene
    )
    return LLMStructured(data=_fix_choices(result.data, skeleton), usage=result.usage)


async def start_scene(
    session: AsyncSession, llm: LLMGateway, profile_id: uuid.UUID, chapter_id: int | None
) -> SceneRead:
    profile = await profile_service.get_profile(session, profile_id)
    chapter = await _pick_chapter(session, profile_id, chapter_id)
    skeleton = ChapterSkeleton.model_validate(chapter.skeleton)
    patterns = await analysis_service.load_patterns(session)

    dressed = await dress_chapter(llm, profile, skeleton, patterns)

    scene = await story_repo.create_scene(
        session,
        profile_id=profile.id,
        chapter_id=chapter.id,
        dressed_scene=dressed.data.model_dump(mode="json"),
        state=SceneState().model_dump(mode="json"),
    )
    await story_repo.add_message(session, scene.id, "narrator", dressed.data.setting, dressed.usage)
    await story_repo.add_message(session, scene.id, "character", dressed.data.opening_line)
    await session.commit()
    return await get_scene(session, scene.id)


# ---------- conversation (d9) ----------


def choice_note(label: str) -> str:
    """Narrator line stored after a choice (also shown to the learner).

    Past tense on purpose: "You decide:" read like an order, so the model thought nothing
    was decided yet.
    """
    return f"You chose: {label}"


def _history(messages: list[Message]) -> list[ChatMessage]:
    """learner -> user, character -> assistant, narrator -> bracketed user note.

    Always ends on a user turn (newer models reject assistant prefill).
    """
    history: list[ChatMessage] = []
    for m in messages:
        if m.role == "character":
            history.append({"role": "assistant", "content": m.content})
        elif m.role == "narrator":
            # narrator notes speak to the learner; label them so "you" is not read as the character
            note = f"[scene note for the learner: {m.content}]"
            history.append({"role": "user", "content": note})
        else:
            history.append({"role": "user", "content": m.content})
    return history


def _character_system(
    dressed: DressedScene,
    skeleton: ChapterSkeleton,
    state: SceneState,
    profile: Profile,
    patterns: list[Pattern],
    weak_codes: list[str],
) -> str:
    """weak_codes: the learner's weakest patterns, woven in beside the chapter's own targets."""
    beats = dressed.beats if len(dressed.beats) == len(skeleton.beats) else skeleton.beats
    i = state.beat_index
    next_beat = beats[i + 1] if i + 1 < len(beats) else "(this is the last beat; end warmly)"
    main = dressed.characters[0]
    if state.choice_made:
        option = next(o for o in skeleton.choice_point.options if o.intent == state.choice_made)
        label = next(
            (c.label for c in dressed.choice_options if c.intent == option.intent), option.intent
        )
        choice_context = (
            f'- the learner ({profile.display_name}) has already decided: "{label}". it is their '
            f"decision, not yours: respond to it right away as {main.name}, the other person in "
            f"the scene, and never make or repeat it yourself. story consequence: "
            f"{option.consequence}"
        )
    else:
        choice_context = f"- a choice is coming soon: {dressed.choice_prompt}"
    return load_prompt(
        "character",
        CHARACTER_PROMPT_VERSION,
        character_name=main.name,
        learner_name=profile.display_name,
        character_role=main.role,
        character_personality=main.personality,
        character_relationship=main.relationship_to_learner,
        setting=dressed.setting,
        learner=_profile_text(profile),
        current_beat=beats[i],
        next_beat=next_beat,
        choice_context=choice_context,
        patterns=_patterns_text(_target_patterns(skeleton, patterns, weak_codes)),
    )


async def _load(session: AsyncSession, scene_id: uuid.UUID) -> tuple[Scene, Chapter, Profile]:
    scene = await story_repo.get_scene(session, scene_id)
    if scene is None:
        raise NotFoundError("scene", scene_id)
    chapter = await curriculum_repo.get_chapter(session, scene.chapter_id)
    profile = await profile_service.get_profile(session, scene.profile_id)
    assert chapter is not None
    return scene, chapter, profile


async def _character_turn(
    llm: LLMGateway, system: str, messages: list[Message]
) -> LLMStructured[CharacterTurn]:
    return await llm.structured("character", system, _history(messages), CharacterTurn)


async def _finish_if_done(
    session: AsyncSession,
    llm: LLMGateway,
    scene: Scene,
    skeleton: ChapterSkeleton,
    state: SceneState,
) -> SceneState:
    if not state.finished:
        return state
    messages = await story_repo.list_messages(session, scene.id)
    learner_lines = [m.content for m in messages if m.role == "learner"]
    feedback = await analysis_service.make_feedback(
        session, llm, scene.id, skeleton, state.choice_made, learner_lines
    )
    # feedback cost is recorded on a narrator row so the scene total stays complete
    await story_repo.add_message(session, scene.id, "narrator", "The scene ends.", feedback.usage)
    scene.status = "finished"
    scene.finished_at = datetime.now(UTC)
    return state.model_copy(update={"feedback": feedback.data})


async def send_message(
    session: AsyncSession, llm: LLMGateway, scene_id: uuid.UUID, content: str
) -> SceneRead:
    scene, chapter, profile = await _load(session, scene_id)
    state = SceneState.model_validate(scene.state)
    if state.finished:
        raise ConflictError("scene is finished")
    if state.awaiting_choice:
        raise ConflictError("make a choice first")

    skeleton = ChapterSkeleton.model_validate(chapter.skeleton)
    dressed = DressedScene.model_validate(scene.dressed_scene)
    patterns = await analysis_service.load_patterns(session)

    learner_msg = await story_repo.add_message(session, scene.id, "learner", content)
    messages = await story_repo.list_messages(session, scene.id)
    previous_line = next((m.content for m in reversed(messages) if m.role == "character"), "")

    # the character reply and the analysis run in parallel: analysis never slows the story
    weak = weakest_patterns(await _stats(session, profile.id))
    system = _character_system(dressed, skeleton, state, profile, patterns, weak)
    turn_result, analysis_result = await asyncio.gather(
        _character_turn(llm, system, messages),
        analysis_service.analyze_message(llm, patterns, previous_line, content),
        return_exceptions=True,
    )
    if isinstance(turn_result, BaseException):
        raise turn_result

    await story_repo.add_message(
        session, scene.id, "character", turn_result.data.reply, turn_result.usage
    )
    if isinstance(analysis_result, BaseException):
        logger.warning("analysis failed for message %s: %s", learner_msg.id, analysis_result)
    else:
        await _store_analysis(session, profile.id, learner_msg, analysis_result, patterns)

    state = apply_turn(state, skeleton, turn_result.data)
    state = await _finish_if_done(session, llm, scene, skeleton, state)
    scene.state = state.model_dump(mode="json")
    await session.commit()
    return await get_scene(session, scene.id)


async def _store_analysis(
    session: AsyncSession,
    profile_id: uuid.UUID,
    learner_msg: Message,
    result: LLMStructured[AnalysisOut],
    patterns: list[Pattern],
) -> None:
    await analysis_service.store_analysis(
        session, profile_id, learner_msg.id, result.data, patterns
    )
    await story_repo.add_usage(session, learner_msg, result.usage)


async def make_choice(
    session: AsyncSession, llm: LLMGateway, scene_id: uuid.UUID, intent: str
) -> SceneRead:
    scene, chapter, profile = await _load(session, scene_id)
    state = SceneState.model_validate(scene.state)
    skeleton = ChapterSkeleton.model_validate(chapter.skeleton)
    dressed = DressedScene.model_validate(scene.dressed_scene)
    try:
        state = apply_choice(state, skeleton, intent)
    except ValueError as e:
        raise ConflictError(str(e)) from e

    label = next((o.label for o in dressed.choice_options if o.intent == intent), intent)
    await story_repo.add_message(session, scene.id, "narrator", choice_note(label))

    patterns = await analysis_service.load_patterns(session)
    messages = await story_repo.list_messages(session, scene.id)
    weak = weakest_patterns(await _stats(session, profile.id))
    system = _character_system(dressed, skeleton, state, profile, patterns, weak)
    turn = await _character_turn(llm, system, messages)
    await story_repo.add_message(session, scene.id, "character", turn.data.reply, turn.usage)

    state = apply_turn(state, skeleton, turn.data)
    state = await _finish_if_done(session, llm, scene, skeleton, state)
    scene.state = state.model_dump(mode="json")
    await session.commit()
    return await get_scene(session, scene.id)


# ---------- read ----------


async def get_scene(session: AsyncSession, scene_id: uuid.UUID) -> SceneRead:
    scene, chapter, _ = await _load(session, scene_id)
    state = SceneState.model_validate(scene.state)
    dressed = DressedScene.model_validate(scene.dressed_scene)
    messages = await story_repo.list_messages(session, scene.id)
    choice = (
        ChoiceRead(prompt=dressed.choice_prompt, options=dressed.choice_options)
        if state.awaiting_choice
        else None
    )
    return SceneRead(
        id=scene.id,
        profile_id=scene.profile_id,
        chapter=chapter_read(chapter),
        status=scene.status,
        setting=dressed.setting,
        characters=dressed.characters,
        beat_index=state.beat_index,
        total_beats=len(ChapterSkeleton.model_validate(chapter.skeleton).beats),
        messages=[MessageRead.model_validate(m) for m in messages],
        choice=choice,
        feedback=state.feedback,
        total_cost_usd=await story_repo.scene_cost(session, scene.id),
    )


async def get_progress(session: AsyncSession, profile_id: uuid.UUID) -> ProgressRead:
    await profile_service.get_profile(session, profile_id)  # 404 for unknown learners
    rec, _ = await _recommend(session, profile_id)
    recommended = None
    if rec is not None:
        titles = {p.code: p.title for p in await analysis_service.load_patterns(session)}
        recommended = RecommendedRead(
            chapter_id=rec.chapter_id,
            weak_patterns=[WeakPattern(code=c, title=titles.get(c, c)) for c in rec.weak_patterns],
            replay=rec.replay,
        )
    return ProgressRead(
        finished_chapter_ids=sorted(await story_repo.finished_chapter_ids(session, profile_id)),
        active_scene_id=await story_repo.active_scene_id(session, profile_id),
        recommended=recommended,
    )
