import uuid
from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.analysis import SceneFeedback

# ---------- llm outputs ----------


class DressedCharacter(BaseModel):
    name: str
    role: str
    personality: str
    relationship_to_learner: str


class DressedChoice(BaseModel):
    intent: str = Field(description="copied exactly from the skeleton option")
    label: str = Field(description="short personalised label shown to the learner")


class DressedScene(BaseModel):
    """A chapter skeleton dressed for one learner's life (output of the dressing prompt)."""

    setting: str = Field(description="2-3 sentences, second person, where and when")
    characters: list[DressedCharacter] = Field(min_length=1, max_length=3)
    beats: list[str] = Field(description="the skeleton beats, personalised, same count and order")
    opening_line: str = Field(description="first line spoken by characters[0]")
    choice_prompt: str
    choice_options: list[DressedChoice] = Field(min_length=2, max_length=4)


class CharacterTurn(BaseModel):
    reply: str = Field(description="what the character says, 1-3 short sentences")
    advance_beat: bool = Field(description="true if the current beat's goal is now done")
    scene_complete: bool = Field(description="true only when the final beat is done")


# ---------- scene state (scenes.state jsonb) ----------


class SceneState(BaseModel):
    beat_index: int = 0
    turns_in_beat: int = 0
    turns: int = 0
    awaiting_choice: bool = False
    choice_made: str | None = None
    finished: bool = False
    feedback: SceneFeedback | None = None


# ---------- api ----------


class ChapterRead(BaseModel):
    id: int
    order_no: int
    title: str
    situation: str
    teaser: str
    target_patterns: list[str]


class SceneCreate(BaseModel):
    profile_id: uuid.UUID
    chapter_id: int | None = Field(default=None, description="omit to get the next chapter")


class LearnerMessageIn(BaseModel):
    content: str = Field(min_length=1, max_length=600)


class ChoiceIn(BaseModel):
    intent: str


class MessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    created_at: datetime


class ChoiceRead(BaseModel):
    prompt: str
    options: list[DressedChoice]


class SceneRead(BaseModel):
    id: uuid.UUID
    profile_id: uuid.UUID
    chapter: ChapterRead
    status: str
    setting: str
    characters: list[DressedCharacter]
    beat_index: int
    total_beats: int
    messages: list[MessageRead]
    choice: ChoiceRead | None = Field(description="set while the learner must choose")
    feedback: SceneFeedback | None
    total_cost_usd: Decimal


class WeakPattern(BaseModel):
    code: str
    title: str


class RecommendedRead(BaseModel):
    chapter_id: int
    weak_patterns: list[WeakPattern] = Field(description="weak patterns this chapter practises")
    replay: bool = Field(description="true when every chapter is done and this one is replayed")


class ProgressRead(BaseModel):
    finished_chapter_ids: list[int]
    active_scene_id: uuid.UUID | None
    recommended: RecommendedRead | None
