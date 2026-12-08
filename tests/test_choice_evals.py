from decimal import Decimal
from typing import Any

import pytest

from app.ai.llm.types import LLMStructured, LLMUsage
from app.schemas.story import CharacterTurn
from evals import run_choice_evals as ev

pytestmark = pytest.mark.anyio


class StubLLM:
    """Character always says the same line; the judge flags a role swap in chapter 1 only."""

    def __init__(self) -> None:
        self.judge_prompts: list[str] = []
        self.histories: list[list[dict[str, str]]] = []

    async def structured(
        self, task: str, system: str, messages: list[Any], schema: type, max_tokens: int = 0
    ) -> LLMStructured[Any]:
        usage = LLMUsage(task, "stub", 0, 0, Decimal("0.001"), 0)  # type: ignore[arg-type]
        if schema is CharacterTurn:
            self.histories.append(messages)
            turn = CharacterTurn(reply="Oh, lovely!", advance_beat=False, scene_complete=False)
            return LLMStructured(data=turn, usage=usage)
        self.judge_prompts.append(system)
        swap = "Elif" in system
        verdict = ev.ChoiceVerdict(
            reacts_to_choice=True, role_swap=swap, borrows_learner_detail=False, reason="ok"
        )
        return LLMStructured(data=verdict, usage=usage)


async def test_choice_eval_runs_every_option_and_scores_the_judge() -> None:
    llm = StubLLM()
    report = await ev.run(reps=1, llm=llm)  # type: ignore[arg-type]

    assert len(report.cases) == 15  # 5 chapters x 3 options
    assert report.rate("reacts_to_choice") == 1.0
    assert report.rate("role_swap") == pytest.approx(3 / 15)  # chapter 1's character is Elif
    assert len(report.failures()) == 3
    assert report.cost == Decimal("0.030")
    # the character sees the real choice note last, the judge sees the reply
    assert llm.histories[0][-1]["content"].startswith("[scene note for the learner: You chose:")
    assert '"Oh, lovely!"' in llm.judge_prompts[0]
