"""Real-llm demo check in one command, run once the anthropic key is in .env.

    uv run python -m app.scripts.verify_demo --yes          # cheap model (LLM_FORCE_CHEAP=true)
    LLM_FORCE_CHEAP=false uv run python -m app.scripts.verify_demo --yes   # demo quality

1. smoke: one text call + one structured call
2. plays chapter 1 for a throwaway profile with typical turkish-speaker mistakes,
   auto-picking the first option at the choice point
3. prints what to eyeball: dressing, implicit correction, analysis, feedback, cost
4. runs the analyzer eval
the throwaway profile (and its scenes) is deleted at the end unless --keep.
"""

import argparse
import asyncio
import logging
import re

from app.ai.llm import get_llm
from app.core.config import get_settings
from app.core.db import SessionLocal, engine
from app.models.profile import Profile
from app.schemas.profile import ProfileCreate
from app.scripts.llm_smoke import main as smoke
from app.services import analysis as analysis_service
from app.services import profile as profile_service
from app.services import story as story_service
from evals import run_evals

LINES = [
    "Hi! Nice to meet you. I am living here since three years.",
    "I used to live in Ankara. I was a student there.",
    "Yes, I am agree, this street is very quiet and nice.",
    "Could you tell me a good place for coffee near here?",
    "If I will have time, I will go there tomorrow.",
    "Thank you so much, see you soon!",
    "Bye, have a nice evening.",
    "See you!",
]

# does the character echo the correct form after "living here since three years"?
CORRECTION = re.compile(r"(for three years|'ve lived|have lived|have been living)", re.I)


def show(title: str) -> None:
    print(f"\n== {title} " + "=" * max(0, 60 - len(title)))


async def play(keep: bool) -> None:
    llm = get_llm()
    async with SessionLocal() as session:
        profile = await profile_service.create_profile(
            session,
            ProfileCreate(
                display_name="Verify",
                city="Izmir",
                occupation="nurse",
                living_situation="lives with a flatmate in a small flat",
                interests=["running", "cooking"],
                goal="talk comfortably with foreign patients",
            ),
        )
        profile_id = profile.id  # keep it: attributes expire after a rollback
        try:
            scene = await story_service.start_scene(session, llm, profile_id, chapter_id=None)
            show(f"dressing: {scene.chapter.title}")
            print("setting :", scene.setting)
            print("people  :", ", ".join(f"{c.name} ({c.role})" for c in scene.characters))
            print("opening :", scene.messages[-1].content)

            show("conversation")
            corrected = None
            for line in LINES:
                if scene.status == "finished":
                    break
                if scene.choice:
                    option = scene.choice.options[0]
                    print(f"   [choice] {scene.choice.prompt} -> {option.label}")
                    scene = await story_service.make_choice(session, llm, scene.id, option.intent)
                    print(f"   {scene.characters[0].name}: {scene.messages[-1].content}")
                    if scene.status == "finished":
                        break
                print(f"   you: {line}")
                scene = await story_service.send_message(session, llm, scene.id, line)
                reply = next(m.content for m in reversed(scene.messages) if m.role == "character")
                print(f"   {scene.characters[0].name}: {reply}   [beat {scene.beat_index}]")
                if corrected is None and "since three years" in line:
                    corrected = bool(CORRECTION.search(reply))

            show("result")
            print("status             :", scene.status)
            print("implicit correction:", {True: "yes", False: "no", None: "not tested"}[corrected])
            print("scene cost (usd)   :", scene.total_cost_usd)
            if scene.feedback:
                print("feedback           :", scene.feedback.summary)
                for tip in scene.feedback.practice:
                    print("  practise         :", tip.pattern_code, "-", tip.tip)

            show("pattern map")
            for m in await analysis_service.get_mastery(session, profile_id):
                if m.attempts:
                    print(f"   {m.code:28} {m.correct}/{m.attempts}  score={m.score}")
        finally:
            if not keep:
                await session.rollback()
                await session.delete(await session.get(Profile, profile_id))
                await session.commit()


async def main(keep: bool) -> None:
    if get_settings().llm_provider != "fake":
        show("smoke")
        await smoke()
    await play(keep)
    show("analyzer eval")
    report = await run_evals.run(limit=None)
    run_evals.print_report(report, n=20)
    await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--yes", action="store_true", help="confirm real (paid) llm calls")
    parser.add_argument("--keep", action="store_true", help="keep the throwaway profile")
    args = parser.parse_args()
    settings = get_settings()
    if settings.llm_provider == "anthropic" and not args.yes:
        model = settings.llm_model_cheap if settings.llm_force_cheap else settings.llm_model_strong
        raise SystemExit(
            f"this makes ~40 real calls (story model: {model}). re-run with --yes to confirm."
        )
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(main(args.keep))
