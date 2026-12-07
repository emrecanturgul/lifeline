"""Hard spending cap for paid llm calls.

Two ledgers, same contract (`check` before a call, `record` after it):
- FileBudget: a local json file. Survives across scripts, evals and the dev server.
- DbBudget:   sums `messages.cost_usd`. For serverless (vercel), where local files vanish;
              every llm call in the app path already stores its cost on a message row.
"""

import asyncio
import json
from decimal import Decimal
from pathlib import Path
from typing import Protocol

from sqlalchemy import func, select

from app.ai.llm.types import LLMError


class LLMBudgetError(LLMError):
    """The configured llm budget is used up; no paid call is sent."""


class Budget(Protocol):
    limit: Decimal

    async def spent(self) -> Decimal: ...

    async def record(self, cost: Decimal) -> None: ...


async def check(budget: Budget) -> None:
    spent = await budget.spent()
    if spent >= budget.limit:
        raise LLMBudgetError(
            f"llm budget used up: ${spent} of ${budget.limit}. "
            "raise LLM_BUDGET_USD or use LLM_PROVIDER=ollama / fake."
        )


class FileBudget:
    def __init__(self, ledger: Path, limit_usd: Decimal) -> None:
        self.ledger = ledger
        self.limit = limit_usd
        self._lock = asyncio.Lock()

    def _read(self) -> Decimal:
        if not self.ledger.is_file():
            return Decimal(0)
        return Decimal(json.loads(self.ledger.read_text(encoding="utf-8"))["spent_usd"])

    async def spent(self) -> Decimal:
        return self._read()

    async def record(self, cost: Decimal) -> None:
        async with self._lock:
            total = self._read() + cost
            self.ledger.write_text(json.dumps({"spent_usd": str(total)}), encoding="utf-8")


class DbBudget:
    def __init__(self, limit_usd: Decimal) -> None:
        self.limit = limit_usd

    async def spent(self) -> Decimal:
        from app.core.db import engine  # lazy: keeps the gateway importable without a db
        from app.models.story import Message

        async with engine.connect() as conn:
            total = await conn.scalar(select(func.coalesce(func.sum(Message.cost_usd), 0)))
        return Decimal(total)

    async def record(self, cost: Decimal) -> None:
        pass  # the story service writes the cost onto the message row
