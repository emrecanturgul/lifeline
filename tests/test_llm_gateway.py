import tempfile
import uuid
from dataclasses import dataclass, field
from decimal import Decimal
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from app.ai.llm.anthropic_gateway import FALLBACK_BETA, AnthropicGateway
from app.ai.llm.pricing import cost_usd
from app.ai.llm.routing import model_for
from app.ai.llm.types import LLMRefusalError
from app.ai.prompts.loader import PromptNotFoundError, load_prompt
from app.core.config import Settings, get_settings

pytestmark = pytest.mark.anyio


@dataclass
class Block:
    type: str
    text: str = ""


@dataclass
class Usage:
    input_tokens: int
    output_tokens: int


@dataclass
class Response:
    model: str
    content: list[Block]
    usage: Usage
    stop_reason: str = "end_turn"
    parsed_output: Any = None


@dataclass
class FakeMessages:
    response: Response
    calls: list[dict[str, Any]] = field(default_factory=list)

    async def create(self, **kwargs: Any) -> Response:
        self.calls.append(kwargs)
        return self.response

    async def parse(self, **kwargs: Any) -> Response:
        self.calls.append(kwargs)
        return self.response


class FakeClient:
    def __init__(self, response: Response) -> None:
        self.beta = type("Beta", (), {"messages": FakeMessages(response)})()


class Answer(BaseModel):
    sentence: str


def settings(**overrides: Any) -> Settings:
    # never touch the real spend ledger from tests
    ledger = Path(tempfile.gettempdir()) / f"lifeline-test-spend-{uuid.uuid4().hex}.json"
    return get_settings().model_copy(update={"llm_spend_file": str(ledger), **overrides})


def test_cost_is_computed_per_million_tokens() -> None:
    assert cost_usd("claude-haiku-5-5", 1_000_000, 1_000_000) == Decimal("0.600000")
    assert cost_usd("claude-opus-5-5", 2_000, 500) == Decimal("0.018000")
    assert cost_usd("unknown-model", 10, 10) == Decimal(0)


def test_routing_respects_dev_cost_guard() -> None:
    guarded = settings(llm_force_cheap=True)
    assert model_for("character", guarded) == guarded.llm_model_cheap

    live = settings(llm_force_cheap=False)
    assert model_for("character", live) == live.llm_model_strong
    assert model_for("analysis", live) == live.llm_model_cheap


async def test_complete_joins_text_and_reports_usage() -> None:
    response = Response(
        model="claude-haiku-5-5",
        content=[Block("thinking"), Block("text", "I used to "), Block("text", "swim.")],
        usage=Usage(1000, 200),
    )
    client = FakeClient(response)
    gateway = AnthropicGateway(settings(llm_force_cheap=True), client=client)

    result = await gateway.complete("character", "sys", [{"role": "user", "content": "hi"}])

    assert result.text == "I used to swim."
    assert result.usage.cost_usd == Decimal("0.000200")
    assert "fallbacks" not in client.beta.messages.calls[0]  # haiku has no fallback


async def test_strong_model_requests_server_side_fallback() -> None:
    response = Response("claude-opus-5-5", [Block("text", "ok")], Usage(10, 10))
    client = FakeClient(response)
    gateway = AnthropicGateway(settings(llm_force_cheap=False), client=client)

    await gateway.complete("character", "sys", [{"role": "user", "content": "hi"}])

    call = client.beta.messages.calls[0]
    assert call["model"] == "claude-opus-5-5"
    assert call["betas"] == [FALLBACK_BETA]
    assert call["fallbacks"] == "default"


async def test_structured_returns_parsed_output() -> None:
    response = Response("claude-haiku-5-5", [], Usage(10, 10), parsed_output=Answer(sentence="hi"))
    gateway = AnthropicGateway(settings(), client=FakeClient(response))

    result = await gateway.structured("analysis", "sys", [], Answer)

    assert result.data == Answer(sentence="hi")


async def test_refusal_raises() -> None:
    response = Response("claude-haiku-5-5", [], Usage(1, 1), stop_reason="refusal")
    gateway = AnthropicGateway(settings(), client=FakeClient(response))

    with pytest.raises(LLMRefusalError):
        await gateway.complete("analysis", "sys", [])


def test_prompt_loader_fills_variables_and_fails_loudly() -> None:
    assert "used to" in load_prompt("smoke", 1, pattern="used to")
    with pytest.raises(KeyError):
        load_prompt("smoke", 1)
    with pytest.raises(PromptNotFoundError):
        load_prompt("smoke", 99)
