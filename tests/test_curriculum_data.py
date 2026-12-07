import json
from pathlib import Path

import pytest

from app.schemas.curriculum import ChapterSkeleton
from app.services.curriculum import load_curriculum


def test_curriculum_files_are_valid() -> None:
    patterns, chapters = load_curriculum()
    assert 12 <= len(patterns) <= 15
    assert len(chapters) == 5
    assert all(p.level == "b1" for p in patterns)


def test_unknown_target_pattern_is_rejected(tmp_path: Path) -> None:
    patterns, chapters = load_curriculum()
    bad = json.loads(chapters[0].model_dump_json())
    bad["target_patterns"] = ["does_not_exist"]
    (tmp_path / "patterns.json").write_text(
        json.dumps([p.model_dump() for p in patterns]), encoding="utf-8"
    )
    (tmp_path / "chapters.json").write_text(json.dumps([bad]), encoding="utf-8")

    with pytest.raises(ValueError, match="unknown patterns"):
        load_curriculum(tmp_path)


def test_choice_point_must_leave_a_beat_after_it() -> None:
    _, chapters = load_curriculum()
    data = json.loads(chapters[0].model_dump_json())
    data["choice_point"]["after_beat"] = len(data["beats"]) - 1

    with pytest.raises(ValueError, match="after_beat"):
        ChapterSkeleton.model_validate(data)
