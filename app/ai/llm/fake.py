"""Deterministic offline llm: lets tests and frontend work run without an api key.

Enable with LLM_PROVIDER=fake. Output is plausible but canned; it is not a quality signal.
"""

import re
from decimal import Decimal
from typing import Any

from pydantic import BaseModel

from app.ai.llm.types import ChatMessage, LLMStructured, LLMTask, LLMText, LLMUsage
from app.schemas.analysis import AnalysisOut, ErrorItem, PatternUse, PracticeTip, SceneFeedback
from app.schemas.story import CharacterTurn, DressedCharacter, DressedChoice, DressedScene

# (pattern code, regex that shows an attempt)
ATTEMPTS = [
    ("present_perfect_since_for", r"\b(since|for)\b.*\b(year|month|week|day)s?\b|\bsince \d{4}\b"),
    ("used_to", r"\bused? to\b"),
    ("would_rather", r"\bi'?d rather\b|\bwould rather\b"),
    ("polite_requests", r"\bcould you\b|\bwould you mind\b"),
    ("agree_disagree", r"\bagree\b"),
    ("make_vs_do", r"\b(make|made|do|did) (a |the )?(mistake|decision|favour|favor|homework)\b"),
    ("first_conditional", r"\bif\b.*\b(will|'ll)\b"),
    ("second_conditional", r"\bif\b.*\b(would|'d)\b"),
    ("suggestions", r"\bwhy don'?t we\b|\bhow about\b|\blet'?s\b"),
    ("comparatives", r"\b\w+er than\b|\bmore \w+ than\b|\bas \w+ as\b"),
]

# (regex, pattern code or None, error type, right form)
MISTAKES = [
    (r"\bi am agree\b", "agree_disagree", "be_with_verb", "I agree"),
    (r"\bi am not agree\b", "agree_disagree", "be_with_verb", "I don't agree"),
    (r"\bsince \w+ years?\b", "present_perfect_since_for", "since_for", "for ... years"),
    (
        r"\bi am (living|working) here (since|for)\b",
        "present_perfect_since_for",
        "tense",
        "I've lived/worked here for/since ...",
    ),
    (r"\bdid a mistake\b", "make_vs_do", "make_do", "made a mistake"),
    (r"\bwould you mind to\b", "polite_requests", "verb_form", "would you mind + V-ing"),
    (r"\bhow about (?!\w+ing\b)\w+", "suggestions", "verb_form", "how about + V-ing"),
    (r"\bmore (cheap|big|small|fast|easy)\b", "comparatives", "comparative", "cheaper / bigger"),
    (r"\bi am (engineer|doctor|teacher|nurse|developer)\b", None, "article", "I am a/an ..."),
]

REPLIES = [
    "Oh really? That's interesting. Tell me a bit more.",
    "I see! And how do you feel about that?",
    "Nice. What happened next?",
    "Hmm, I understand. What would you like to do?",
]


def _usage(task: LLMTask) -> LLMUsage:
    return LLMUsage(task, "fake", 0, 0, Decimal(0), 0)


def fake_analysis(text: str) -> AnalysisOut:
    low = text.lower()
    errors: list[ErrorItem] = []
    wrong_codes: set[str] = set()
    for rx, code, kind, right in MISTAKES:
        m = re.search(rx, low)
        if m:
            errors.append(ErrorItem(type=kind, wrong=m.group(0), right=right))
            if code:
                wrong_codes.add(code)
    used = [
        PatternUse(code=code, correct=code not in wrong_codes, evidence=m.group(0))
        for code, rx in ATTEMPTS
        if (m := re.search(rx, low))
    ]
    used += [
        PatternUse(code=c, correct=False, evidence=text[:60])
        for c in wrong_codes
        if c not in {u.code for u in used}
    ]
    return AnalysisOut(patterns_used=used, errors=errors)


class FakeGateway:
    def __init__(self) -> None:
        self.turn = 0

    async def complete(
        self, task: LLMTask, system: str, messages: list[ChatMessage], max_tokens: int = 16000
    ) -> LLMText:
        return LLMText(text="This is a fake reply.", usage=_usage(task))

    async def structured[T: BaseModel](
        self,
        task: LLMTask,
        system: str,
        messages: list[ChatMessage],
        schema: type[T],
        max_tokens: int = 16000,
    ) -> LLMStructured[T]:
        data: Any
        if schema is DressedScene:
            data = DressedScene(
                setting="You are at home after a long day. Someone knocks on your door.",
                characters=[
                    DressedCharacter(
                        name="Deniz",
                        role="neighbour",
                        personality="friendly and curious",
                        relationship_to_learner="just met",
                    )
                ],
                beats=[],
                opening_line="Hi! I'm Deniz. How long have you lived here?",
                choice_prompt="What do you do?",
                choice_options=[DressedChoice(intent="-", label=f"option {i}") for i in (1, 2, 3)],
            )
        elif schema is CharacterTurn:
            self.turn += 1
            data = CharacterTurn(
                reply=REPLIES[self.turn % len(REPLIES)],
                advance_beat=True,
                scene_complete="(this is the last beat" in system,
            )
        elif schema is AnalysisOut:
            data = fake_analysis(messages[-1]["content"] if messages else "")
        elif schema is SceneFeedback:
            data = SceneFeedback(
                summary="Güzel bir sahneydi! Karakterle doğal bir şekilde konuştun.",
                went_well=["Sorulara cevap verip sohbeti sürdürdün."],
                practice=[
                    PracticeTip(
                        pattern_code="present_perfect_since_for",
                        tip="Süre için 'for', başlangıç noktası için 'since' kullan.",
                        example="I've lived here for three years.",
                    )
                ],
            )
        else:
            raise NotImplementedError(f"fake llm has no answer for {schema.__name__}")
        return LLMStructured(data=data, usage=_usage(task))
