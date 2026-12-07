from types import SimpleNamespace

from app.models.curriculum import Pattern
from app.schemas.story import DressedCharacter, DressedChoice, DressedScene, SceneState
from app.services import story
from app.services.curriculum import load_curriculum

SEEDS, CHAPTERS = load_curriculum()
SKELETON = CHAPTERS[0]
PATTERNS = [
    Pattern(
        id=i,
        code=p.code,
        title=p.title,
        level=p.level,
        description=p.description,
        examples=p.examples.model_dump(),
    )
    for i, p in enumerate(SEEDS, 1)
]
DRESSED = DressedScene(
    setting="You are at home after your shift.",
    characters=[
        DressedCharacter(
            name="Elif", role="neighbour", personality="kind", relationship_to_learner="new"
        )
    ],
    beats=list(SKELETON.beats),
    opening_line="Hi!",
    choice_prompt="What do you do?",
    choice_options=[
        DressedChoice(intent=o.intent, label=f"label {i}")
        for i, o in enumerate(SKELETON.choice_point.options)
    ],
)
PROFILE = SimpleNamespace(
    display_name="Zeynep",
    city="Izmir",
    occupation="nurse",
    living_situation="flat",
    interests=[],
    goal="talk",
    level="b1",
)


def test_narrator_notes_are_marked_as_addressed_to_the_learner() -> None:
    msgs = [SimpleNamespace(role="narrator", content="You chose: invite her for tea")]
    assert story._history(msgs) == [
        {"role": "user", "content": "[scene note for the learner: You chose: invite her for tea]"}
    ]


def test_choice_is_framed_as_the_learners_finished_decision() -> None:
    state = SceneState(beat_index=3, choice_made=SKELETON.choice_point.options[0].intent)
    system = story._character_system(DRESSED, SKELETON, state, PROFILE, PATTERNS, [])
    assert story.CHARACTER_PROMPT_VERSION == 2
    assert "You are only Elif. The learner is Zeynep." in system
    assert 'the learner (Zeynep) has already decided: "label 0"' in system
    assert "it is their decision, not yours" in system
