"""Pure scene state machine: no db, no llm. Easy to test, easy to reason about.

beats:   0 ── 1 ── ... ── after_beat ──[choice]── ... ── last
                                 ^ the learner must choose before the story continues
"""

from app.schemas.curriculum import ChapterSkeleton
from app.schemas.story import CharacterTurn, SceneState

MAX_TURNS = 14  # safety net so a scene always ends
# pacing: a beat never lasts longer than this many turns, even if the model never says
# advance_beat (small local models often don't). the story always moves.
MAX_TURNS_PER_BEAT = 2


def apply_turn(state: SceneState, skeleton: ChapterSkeleton, turn: CharacterTurn) -> SceneState:
    s = state.model_copy()
    s.turns += 1
    last_beat = len(skeleton.beats) - 1

    paced_out_of_last_beat = False
    if turn.advance_beat or s.turns_in_beat + 1 >= MAX_TURNS_PER_BEAT:
        if s.beat_index < last_beat:
            s.beat_index += 1
        else:
            paced_out_of_last_beat = True
        s.turns_in_beat = 0
    else:
        s.turns_in_beat += 1

    reached_choice = s.beat_index > skeleton.choice_point.after_beat
    out_of_turns = s.turns >= MAX_TURNS

    if s.choice_made is None:
        # the story cannot finish without the choice; force it when the beat or turn limit hits
        if reached_choice or out_of_turns or turn.scene_complete:
            s.awaiting_choice = True
        return s

    done_by_story = turn.scene_complete and s.beat_index >= last_beat
    if done_by_story or paced_out_of_last_beat or out_of_turns:
        s.finished = True
    return s


def apply_choice(state: SceneState, skeleton: ChapterSkeleton, intent: str) -> SceneState:
    intents = {o.intent for o in skeleton.choice_point.options}
    if not state.awaiting_choice:
        raise ValueError("no choice is pending")
    if intent not in intents:
        raise ValueError(f"unknown intent: {intent}")
    s = state.model_copy()
    s.choice_made = intent
    s.awaiting_choice = False
    s.beat_index = max(s.beat_index, skeleton.choice_point.after_beat + 1)
    s.turns_in_beat = 0
    return s


def mastery_score(correct: int, attempts: int) -> float:
    """Laplace-smoothed success rate: 0.5 with no data, moves towards the real rate."""
    return (correct + 1) / (attempts + 2)
