from typing import Literal

from pydantic import BaseModel, Field

# typical turkish-speaker error types (demo catalog)
ErrorType = Literal[
    "article",  # a/an/the missing or wrong
    "tense",  # wrong tense, e.g. present instead of present perfect
    "since_for",  # since/for confusion
    "be_with_verb",  # "i am agree", "i am live"
    "make_do",  # make/do confusion
    "word_order",  # turkish-like word order
    "preposition",  # wrong preposition ("taller from me")
    "verb_form",  # wrong form after a verb/phrase ("mind to do", "let's to go")
    "comparative",  # "more cheap"
    "other",
]


class PatternUse(BaseModel):
    code: str = Field(description="pattern code from the catalog")
    correct: bool
    evidence: str = Field(description="the learner's words that show the pattern")


class ErrorItem(BaseModel):
    type: ErrorType
    wrong: str
    right: str


class AnalysisOut(BaseModel):
    """Output of the analyzer prompt for one learner message."""

    patterns_used: list[PatternUse]
    errors: list[ErrorItem]


class PracticeTip(BaseModel):
    pattern_code: str
    tip: str = Field(description="one sentence in turkish")
    example: str = Field(description="one english example sentence")


class SceneFeedback(BaseModel):
    summary: str = Field(description="2-3 friendly sentences in turkish")
    went_well: list[str] = Field(max_length=3, description="turkish")
    practice: list[PracticeTip] = Field(max_length=3)


class MasteryRead(BaseModel):
    code: str
    title: str
    score: float
    attempts: int
    correct: int
