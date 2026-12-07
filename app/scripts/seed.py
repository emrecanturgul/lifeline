"""Seed the curriculum: `uv run python -m app.scripts.seed`"""

import asyncio

from app.core.db import SessionLocal, engine
from app.services.curriculum import seed_curriculum


async def main() -> None:
    async with SessionLocal() as session:
        summary = await seed_curriculum(session)
    await engine.dispose()
    print(f"seeded: {summary['patterns']} patterns, {summary['chapters']} chapters")


if __name__ == "__main__":
    asyncio.run(main())
