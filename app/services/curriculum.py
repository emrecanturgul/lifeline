import json
from pathlib import Path

from pydantic import TypeAdapter
from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import curriculum as curriculum_repo
from app.schemas.curriculum import ChapterSkeleton, PatternSeed

DATA_DIR = Path(__file__).resolve().parents[2] / "data"


def load_curriculum(
    data_dir: Path = DATA_DIR,
) -> tuple[list[PatternSeed], list[ChapterSkeleton]]:
    """Read and validate the pattern catalog and chapter skeletons (quality gate v0)."""
    patterns = TypeAdapter(list[PatternSeed]).validate_json(
        (data_dir / "patterns.json").read_bytes()
    )
    chapters = TypeAdapter(list[ChapterSkeleton]).validate_json(
        (data_dir / "chapters.json").read_bytes()
    )

    codes = [p.code for p in patterns]
    if len(codes) != len(set(codes)):
        raise ValueError("duplicate pattern codes in patterns.json")

    order_nos = [c.order_no for c in chapters]
    if len(order_nos) != len(set(order_nos)):
        raise ValueError("duplicate order_no in chapters.json")

    known = set(codes)
    for chapter in chapters:
        unknown = set(chapter.target_patterns) - known
        if unknown:
            raise ValueError(f"chapter {chapter.order_no} targets unknown patterns: {unknown}")

    return patterns, chapters


async def seed_curriculum(session: AsyncSession, data_dir: Path = DATA_DIR) -> dict[str, int]:
    """Validate data files and upsert them. Safe to run many times."""
    patterns, chapters = load_curriculum(data_dir)

    code_to_id = await curriculum_repo.upsert_patterns(session, [p.model_dump() for p in patterns])
    chapter_rows = [
        {
            "order_no": c.order_no,
            "level": c.level,
            "title": c.title,
            "situation": c.situation,
            "target_pattern_ids": [code_to_id[code] for code in c.target_patterns],
            "skeleton": json.loads(c.model_dump_json()),
            "status": "ready",
        }
        for c in chapters
    ]
    written = await curriculum_repo.upsert_chapters(session, chapter_rows)
    await session.commit()
    return {"patterns": len(code_to_id), "chapters": written}
