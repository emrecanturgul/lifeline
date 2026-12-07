from app.services.recommend import (
    ChapterTargets,
    PatternStat,
    recommend_chapter,
    weakest_patterns,
    weakness,
)

CHAPTERS = [
    ChapterTargets(1, 1, ("present_perfect_since_for", "used_to")),
    ChapterTargets(2, 2, ("polite_requests", "past_simple_vs_continuous")),
    ChapterTargets(3, 3, ("going_to_vs_will", "suggestions", "would_rather")),
    ChapterTargets(4, 4, ("agree_disagree", "comparatives", "make_vs_do")),
]


def stat(code: str, correct: int, attempts: int) -> PatternStat:
    return PatternStat(code, (correct + 1) / (attempts + 2), attempts)


def test_no_data_keeps_story_order() -> None:
    rec = recommend_chapter(CHAPTERS, [], finished={1})
    assert rec is not None
    assert rec.chapter_id == 2
    assert rec.weak_patterns == ()
    assert not rec.replay


def test_weak_pattern_pulls_its_chapter_forward() -> None:
    stats = [stat("agree_disagree", 0, 2), stat("used_to", 1, 1)]
    rec = recommend_chapter(CHAPTERS, stats, finished={1})
    assert rec is not None
    assert rec.chapter_id == 4
    assert rec.weak_patterns == ("agree_disagree",)


def test_comfortable_patterns_do_not_count() -> None:
    assert weakness(stat("used_to", 3, 3)) == 0.0
    assert weakness(None) == 0.0
    assert weakness(stat("used_to", 0, 1)) > 0


def test_replay_weakest_chapter_when_all_finished() -> None:
    stats = [stat("polite_requests", 0, 3)]
    rec = recommend_chapter(CHAPTERS, stats, finished={1, 2, 3, 4})
    assert rec is not None
    assert rec.chapter_id == 2
    assert rec.replay


def test_weakest_patterns_are_ranked() -> None:
    stats = [stat("a", 1, 2), stat("b", 0, 3), stat("c", 4, 4), stat("d", 0, 0)]
    assert weakest_patterns(stats) == ["b", "a"]
