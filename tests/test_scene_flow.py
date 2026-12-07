import pytest

from app.ai.llm.fake import fake_analysis
from app.schemas.story import CharacterTurn, SceneState
from app.services.curriculum import load_curriculum
from app.services.scene_flow import (
    MAX_TURNS_PER_BEAT,
    apply_choice,
    apply_turn,
    mastery_score,
)

_, CHAPTERS = load_curriculum()
SKELETON = CHAPTERS[0]  # 5 beats, choice after beat 2
ADVANCE = CharacterTurn(reply="...", advance_beat=True, scene_complete=False)
STAY = CharacterTurn(reply="...", advance_beat=False, scene_complete=False)
END = CharacterTurn(reply="...", advance_beat=True, scene_complete=True)


def play(state: SceneState, *turns: CharacterTurn) -> SceneState:
    for turn in turns:
        state = apply_turn(state, SKELETON, turn)
    return state


def test_choice_is_required_after_the_choice_beat() -> None:
    state = play(SceneState(), ADVANCE, ADVANCE)
    assert not state.awaiting_choice
    state = play(state, ADVANCE)  # beat 3 > after_beat 2
    assert state.awaiting_choice and not state.finished


def test_scene_cannot_finish_before_the_choice() -> None:
    state = play(SceneState(), END)
    assert state.awaiting_choice
    assert not state.finished


def test_full_scene_finishes_after_choice_and_last_beat() -> None:
    state = play(SceneState(), ADVANCE, ADVANCE, ADVANCE)
    intent = SKELETON.choice_point.options[0].intent
    state = apply_choice(state, SKELETON, intent)
    assert state.choice_made == intent and not state.awaiting_choice
    state = play(state, ADVANCE)
    assert not state.finished
    state = play(state, END)
    assert state.finished


def test_stalling_model_still_reaches_choice_and_end() -> None:
    """a model that never says advance_beat (seen with llama3) must not freeze the story."""
    state = SceneState()
    turns = 0
    while not state.awaiting_choice:
        state = play(state, STAY)
        turns += 1
        assert turns <= (SKELETON.choice_point.after_beat + 1) * MAX_TURNS_PER_BEAT
    state = apply_choice(state, SKELETON, SKELETON.choice_point.options[1].intent)
    while not state.finished:
        state = play(state, STAY)
        turns += 1
        assert turns <= len(SKELETON.beats) * MAX_TURNS_PER_BEAT + 1


def test_a_beat_lasts_at_most_the_pacing_limit() -> None:
    state = play(SceneState(), *[STAY] * (MAX_TURNS_PER_BEAT - 1))
    assert state.beat_index == 0
    state = play(state, STAY)
    assert state.beat_index == 1 and state.turns_in_beat == 0


def test_invalid_choices_are_rejected() -> None:
    with pytest.raises(ValueError, match="no choice"):
        apply_choice(SceneState(), SKELETON, SKELETON.choice_point.options[0].intent)
    with pytest.raises(ValueError, match="unknown intent"):
        apply_choice(SceneState(awaiting_choice=True), SKELETON, "fly away")


def test_mastery_score_is_smoothed() -> None:
    assert mastery_score(0, 0) == 0.5
    assert mastery_score(1, 1) == pytest.approx(2 / 3)
    assert mastery_score(0, 3) == pytest.approx(1 / 5)


def test_fake_analyzer_catches_typical_turkish_errors() -> None:
    out = fake_analysis("I am agree with you, I am living here since three years.")
    types = {e.type for e in out.errors}
    assert {"be_with_verb", "since_for"} <= types
    used = {u.code: u.correct for u in out.patterns_used}
    assert used["agree_disagree"] is False
    assert used["present_perfect_since_for"] is False

    good = fake_analysis("I've lived here for three years and I used to live in Izmir.")
    assert {u.code for u in good.patterns_used if u.correct} >= {
        "present_perfect_since_for",
        "used_to",
    }
    assert good.errors == []
