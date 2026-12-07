import json
from decimal import Decimal
from pathlib import Path

import httpx
import pytest
from pydantic import BaseModel

from app.ai.llm.budget import FileBudget, LLMBudgetError, check
from app.ai.llm.ollama_gateway import OllamaGateway
from app.ai.llm.types import LLMError
from app.core.config import get_settings

pytestmark = pytest.mark.anyio


class Answer(BaseModel):
    sentence: str


async def test_budget_records_and_blocks(tmp_path: Path) -> None:
    budget = FileBudget(tmp_path / "spend.json", Decimal("0.01"))
    await check(budget)
    await budget.record(Decimal("0.006"))
    await check(budget)  # still under the cap
    await budget.record(Decimal("0.005"))
    assert await budget.spent() == Decimal("0.011")
    with pytest.raises(LLMBudgetError, match="budget used up"):
        await check(budget)


def ollama(handler) -> OllamaGateway:  # noqa: ANN001
    client = httpx.AsyncClient(base_url="http://ollama", transport=httpx.MockTransport(handler))
    return OllamaGateway(get_settings(), client=client)


def reply(content: str) -> httpx.Response:
    return httpx.Response(
        200, json={"message": {"content": content}, "prompt_eval_count": 12, "eval_count": 5}
    )


async def test_ollama_structured_sends_schema_and_parses() -> None:
    seen: list[dict] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return reply('{"sentence": "I used to swim."}')

    result = await ollama(handler).structured("analysis", "sys", [], Answer)

    assert result.data == Answer(sentence="I used to swim.")
    assert result.usage.cost_usd == 0 and result.usage.tokens_in == 12
    assert seen[0]["format"]["properties"]["sentence"]["type"] == "string"
    assert seen[0]["messages"][0]["role"] == "system"


async def test_ollama_retries_once_then_fails_on_bad_json() -> None:
    calls = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        return reply("not json")

    with pytest.raises(LLMError, match="did not match"):
        await ollama(handler).structured("analysis", "sys", [], Answer)
    assert calls == 2


async def test_ollama_down_is_a_clear_error() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError("refused")

    with pytest.raises(LLMError, match="ollama unreachable"):
        await ollama(handler).complete("smoke", "sys", [])
