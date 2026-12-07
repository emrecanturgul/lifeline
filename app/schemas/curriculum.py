from typing import Literal

from pydantic import BaseModel, Field, model_validator

Level = Literal["a2", "b1", "b2"]


class CommonError(BaseModel):
    wrong: str
    right: str
    why: str = Field(description="short reason, often turkish interference")


class PatternExamples(BaseModel):
    correct: list[str] = Field(min_length=2)
    common_errors: list[CommonError] = Field(min_length=1)


class PatternSeed(BaseModel):
    code: str = Field(pattern=r"^[a-z0-9_]+$")
    title: str
    level: Level
    description: str
    examples: PatternExamples


class CharacterRole(BaseModel):
    role: str = Field(description="life-independent role, e.g. 'neighbour', 'colleague'")
    personality: str
    purpose: str = Field(description="what this character does for the chapter's goal")


class ChoiceOption(BaseModel):
    intent: str = Field(description="what the learner wants to do, not a ready sentence")
    description: str
    consequence: str = Field(description="how the story reacts to this choice")


class ChoicePoint(BaseModel):
    after_beat: int = Field(ge=0, description="index of the beat after which the choice comes")
    prompt: str
    options: list[ChoiceOption] = Field(min_length=2, max_length=4)


class ChapterSkeleton(BaseModel):
    """Life-independent chapter: dressing turns it into a personal scene later."""

    order_no: int = Field(ge=1)
    title: str
    level: Level
    situation: str
    teaser: str = Field(default="", description="one short line in turkish shown to the learner")
    target_patterns: list[str] = Field(min_length=1, max_length=3)
    learner_goal: str
    characters: list[CharacterRole] = Field(min_length=1, max_length=3)
    beats: list[str] = Field(min_length=3, max_length=6)
    choice_point: ChoicePoint
    success_criteria: list[str] = Field(min_length=1)

    @model_validator(mode="after")
    def choice_inside_beats(self) -> "ChapterSkeleton":
        if self.choice_point.after_beat >= len(self.beats) - 1:
            raise ValueError("choice_point.after_beat must leave at least one beat after it")
        return self
