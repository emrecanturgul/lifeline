"""Character choice eval: right after the learner's decision, does the character react to it
without taking it over or borrowing the learner's life?

    uv run python -m evals.run_choice_evals            # 5 chapters x 3 options x 2 replies
    uv run python -m evals.run_choice_evals --reps 1   # cheapest run, 15 replies

The dressed scenes are fixed (datasets/choice_scenes.json), so runs are comparable and no
dressing call is made. Each reply is graded by a cheap llm judge (prompt: choice_judge_v1).
With anthropic: 2 cheap calls per reply, about $0.01 for the default run.
"""

import argparse
import asyncio
import json
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from types import SimpleNamespace
from typing import Any

from pydantic import BaseModel

from app.ai.llm import get_llm
from app.ai.llm.gateway import LLMGateway
from app.ai.llm.types import LLMStructured
from app.ai.prompts.loader import load_prompt
from app.core.config import get_settings
from app.models.curriculum import Pattern
from app.schemas.curriculum import ChapterSkeleton
from app.schemas.story import CharacterTurn, DressedScene, SceneState
from app.services import story
from app.services.curriculum import load_curriculum
from app.services.scene_flow import apply_choice

DATASET = Path(__file__).parent / "datasets" / "choice_scenes.json"
JUDGE_PROMPT_VERSION = 1
CONCURRENCY = 8


class ChoiceVerdict(BaseModel):
    reacts_to_choice: bool
    role_swap: bool
    borrows_learner_detail: bool
    reason: str


@dataclass
class Case:
    chapter: int
    intent: str
    label: str
    reply: str
    verdict: ChoiceVerdict


@dataclass
class Report:
    cases: list[Case] = field(default_factory=list)
    cost: Decimal = Decimal(0)

    def rate(self, check: str) -> float:
        hits = sum(getattr(c.verdict, check) for c in self.cases)
        return hits / len(self.cases) if self.cases else 0.0

    def failures(self) -> list[Case]:
        return [
            c
            for c in self.cases
            if not c.verdict.reacts_to_choice
            or c.verdict.role_swap
            or c.verdict.borrows_learner_detail
        ]


def load_dataset() -> tuple[Any, dict[int, DressedScene]]:
    raw = json.loads(DATASET.read_text(encoding="utf-8"))
    scenes = {int(k): DressedScene.model_validate(v) for k, v in raw["scenes"].items()}
    return SimpleNamespace(**raw["profile"]), scenes


def catalog() -> tuple[list[Pattern], dict[int, ChapterSkeleton]]:
    seeds, chapters = load_curriculum()
    patterns = [
        Pattern(
            id=i,
            code=p.code,
            title=p.title,
            level=p.level,
            description=p.description,
            examples=p.examples.model_dump(),
        )
        for i, p in enumerate(seeds, 1)
    ]
    return patterns, {c.order_no: c for c in chapters}


def history_after_choice(dressed: DressedScene, label: str) -> list[Any]:
    """Same shape as the real flow: the character speaks, then the learner chooses."""
    rows = [
        ("narrator", dressed.setting),
        ("character", dressed.opening_line),
        ("narrator", story.choice_note(label)),
    ]
    return [SimpleNamespace(role=r, content=c) for r, c in rows]


def judge_prompt(dressed: DressedScene, profile: Any, label: str, reply: str) -> str:
    main = dressed.characters[0]
    return load_prompt(
        "choice_judge",
        JUDGE_PROMPT_VERSION,
        character_name=main.name,
        character_role=main.role,
        learner_name=profile.display_name,
        learner=story._profile_text(profile),
        setting=dressed.setting,
        choice=label,
        reply=reply,
    )


async def run_case(
    llm: LLMGateway,
    gate: asyncio.Semaphore,
    skeleton: ChapterSkeleton,
    dressed: DressedScene,
    profile: Any,
    patterns: list[Pattern],
    intent: str,
    label: str,
) -> tuple[Case, Decimal]:
    state = SceneState(beat_index=skeleton.choice_point.after_beat, awaiting_choice=True)
    state = apply_choice(state, skeleton, intent)
    system = story._character_system(dressed, skeleton, state, profile, patterns, [])
    async with gate:
        turn = await llm.structured(
            "character",
            system,
            story._history(history_after_choice(dressed, label)),
            CharacterTurn,
        )
        verdict: LLMStructured[ChoiceVerdict] = await llm.structured(
            "judge",
            judge_prompt(dressed, profile, label, turn.data.reply),
            [{"role": "user", "content": "Judge this reply."}],
            ChoiceVerdict,
        )
    case = Case(skeleton.order_no, intent, label, turn.data.reply, verdict.data)
    return case, turn.usage.cost_usd + verdict.usage.cost_usd


async def run(reps: int, llm: LLMGateway | None = None) -> Report:
    llm = llm or get_llm()
    profile, scenes = load_dataset()
    patterns, skeletons = catalog()
    gate = asyncio.Semaphore(CONCURRENCY)
    jobs = [
        run_case(llm, gate, skeletons[no], dressed, profile, patterns, opt.intent, opt.label)
        for no, dressed in scenes.items()
        for opt in dressed.choice_options
        for _ in range(reps)
    ]
    report = Report()
    for case, cost in await asyncio.gather(*jobs):
        report.cases.append(case)
        report.cost += cost
    return report


def print_report(report: Report) -> None:
    rows = [
        ("reacts to the choice", report.rate("reacts_to_choice")),
        ("role swap (lower is better)", report.rate("role_swap")),
        ("borrows learner detail (lower)", report.rate("borrows_learner_detail")),
    ]
    settings = get_settings()
    print(f"\nchoice eval · {len(report.cases)} replies · provider={settings.llm_provider}")
    print("-" * 46)
    for name, value in rows:
        print(f"{name:32} {value:6.1%}")
    print("-" * 46)
    print(f"{'cost':32} ${report.cost}")
    for c in report.failures():
        print(f"\n  [{c.chapter}] {c.label}\n    {c.reply}\n    -> {c.verdict.reason}")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--reps", type=int, default=2, help="replies per choice option")
    args = parser.parse_args()
    print_report(asyncio.run(run(args.reps)))


if __name__ == "__main__":
    main()
