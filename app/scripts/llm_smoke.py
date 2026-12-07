"""One tiny real llm call to verify the key, routing and cost logging.

Costs a fraction of a cent on the cheap model:  uv run python -m app.scripts.llm_smoke
"""

import asyncio
import logging

from pydantic import BaseModel

from app.ai.llm import get_llm
from app.ai.prompts.loader import load_prompt


class SmokeAnswer(BaseModel):
    sentence: str
    uses_pattern: bool


async def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    llm = get_llm()
    system = load_prompt("smoke", 1, pattern="used to + V1")
    messages = [{"role": "user", "content": "Go."}]

    text = await llm.complete("smoke", system, messages, max_tokens=2000)
    print(f"complete   -> {text.text!r}  (${text.usage.cost_usd}, {text.usage.model})")

    parsed = await llm.structured("smoke", system, messages, SmokeAnswer, max_tokens=2000)
    print(f"structured -> {parsed.data!r}  (${parsed.usage.cost_usd})")


if __name__ == "__main__":
    asyncio.run(main())
