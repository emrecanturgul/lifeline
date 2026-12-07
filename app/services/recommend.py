"""Hidden curriculum: pure ranking logic, no db and no llm.

weakness(pattern) = 1 - score   when the learner tried it and score < WEAK_THRESHOLD
                  = 0           otherwise (no data, or already comfortable)

next chapter = the unfinished chapter whose target patterns carry the most weakness;
ties keep the story order. when every chapter is finished, the weakest one is replayed.
"""

from dataclasses import dataclass

WEAK_THRESHOLD = 0.6  # same line the pattern map uses for "çalışılmalı"


@dataclass(frozen=True)
class PatternStat:
    code: str
    score: float
    attempts: int


@dataclass(frozen=True)
class ChapterTargets:
    id: int
    order_no: int
    target_patterns: tuple[str, ...]


@dataclass(frozen=True)
class Recommendation:
    chapter_id: int
    weak_patterns: tuple[str, ...]  # weak codes this chapter practises, weakest first
    replay: bool


def weakness(stat: PatternStat | None) -> float:
    if stat is None or stat.attempts == 0 or stat.score >= WEAK_THRESHOLD:
        return 0.0
    return 1.0 - stat.score


def weakest_patterns(stats: list[PatternStat], limit: int = 2) -> list[str]:
    weak = [s for s in stats if weakness(s) > 0]
    weak.sort(key=lambda s: (-weakness(s), -s.attempts, s.code))
    return [s.code for s in weak[:limit]]


def recommend_chapter(
    chapters: list[ChapterTargets], stats: list[PatternStat], finished: set[int]
) -> Recommendation | None:
    if not chapters:
        return None
    by_code = {s.code: s for s in stats}

    def pressure(c: ChapterTargets) -> float:
        return sum(weakness(by_code.get(code)) for code in c.target_patterns)

    remaining = [c for c in chapters if c.id not in finished]
    replay = not remaining
    pool = chapters if replay else remaining
    best = min(pool, key=lambda c: (-pressure(c), c.order_no))
    weak = sorted(
        (code for code in best.target_patterns if weakness(by_code.get(code)) > 0),
        key=lambda code: -weakness(by_code.get(code)),
    )
    return Recommendation(chapter_id=best.id, weak_patterns=tuple(weak), replay=replay)
