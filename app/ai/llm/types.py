from dataclasses import dataclass
from decimal import Decimal
from typing import Literal, TypedDict

# every llm call names its task; routing and logging are keyed by it
LLMTask = Literal["character", "dressing", "feedback", "analysis", "judge", "smoke"]


class ChatMessage(TypedDict):
    role: Literal["user", "assistant"]
    content: str


@dataclass(frozen=True)
class LLMUsage:
    task: LLMTask
    model: str
    tokens_in: int
    tokens_out: int
    cost_usd: Decimal
    latency_ms: int


@dataclass(frozen=True)
class LLMText:
    text: str
    usage: LLMUsage


@dataclass(frozen=True)
class LLMStructured[T]:
    data: T
    usage: LLMUsage


class LLMError(Exception):
    """Any failure talking to the llm provider."""


class LLMRefusalError(LLMError):
    """The model declined the request (stop_reason == 'refusal')."""
