"""Hard spending cap for paid llm calls, persisted across runs in a local ledger file.

The ledger lives next to the project (gitignored). Every paid call is checked *before* it is
sent and recorded after it returns, so the cap holds across scripts, evals and the server.
"""

import asyncio
import json
from decimal import Decimal
from pathlib import Path

from app.ai.llm.types import LLMError


class LLMBudgetError(LLMError):
    """The configured llm budget is used up; no paid call is sent."""


class Budget:
    def __init__(self, ledger: Path, limit_usd: Decimal) -> None:
        self.ledger = ledger
        self.limit = limit_usd
        self._lock = asyncio.Lock()

    def spent(self) -> Decimal:
        if not self.ledger.is_file():
            return Decimal(0)
        return Decimal(json.loads(self.ledger.read_text(encoding="utf-8"))["spent_usd"])

    def check(self) -> None:
        spent = self.spent()
        if spent >= self.limit:
            raise LLMBudgetError(
                f"llm budget used up: ${spent} of ${self.limit}. "
                "raise LLM_BUDGET_USD in .env or use LLM_PROVIDER=ollama / fake."
            )

    async def record(self, cost: Decimal) -> Decimal:
        async with self._lock:
            total = self.spent() + cost
            self.ledger.write_text(json.dumps({"spent_usd": str(total)}), encoding="utf-8")
            return total
