import logging
import time
from pathlib import Path
from typing import Any

import anthropic
from pydantic import BaseModel

from app.ai.llm.budget import Budget, DbBudget, FileBudget, check
from app.ai.llm.pricing import cost_usd
from app.ai.llm.routing import model_for
from app.ai.llm.types import (
    ChatMessage,
    LLMError,
    LLMRefusalError,
    LLMStructured,
    LLMTask,
    LLMText,
    LLMUsage,
)
from app.core.config import Settings

logger = logging.getLogger(__name__)

# models that accept the server-side refusal fallback; haiku does not
FALLBACK_MODELS = frozenset({"claude-opus-5-5", "claude-sonnet-5-5"})
FALLBACK_BETA = "server-side-fallback-2026-07-01"


def _default_budget(settings: Settings) -> Budget:
    if settings.llm_budget_source == "db":
        return DbBudget(settings.llm_budget_usd)
    return FileBudget(Path(settings.llm_spend_file), settings.llm_budget_usd)


class AnthropicGateway:
    def __init__(
        self, settings: Settings, client: Any | None = None, budget: Budget | None = None
    ) -> None:
        self._settings = settings
        self._budget = budget or _default_budget(settings)
        key = settings.anthropic_api_key.get_secret_value() if settings.anthropic_api_key else None
        self._client = client or anthropic.AsyncAnthropic(
            api_key=key, timeout=settings.llm_timeout_s, max_retries=settings.llm_max_retries
        )

    async def complete(
        self, task: LLMTask, system: str, messages: list[ChatMessage], max_tokens: int = 16000
    ) -> LLMText:
        model = model_for(task, self._settings)
        started = time.perf_counter()
        response = await self._call(
            self._client.beta.messages.create, model, system, messages, max_tokens
        )
        text = "".join(block.text for block in response.content if block.type == "text")
        return LLMText(text=text, usage=self._usage(task, response, started))

    async def structured[T: BaseModel](
        self,
        task: LLMTask,
        system: str,
        messages: list[ChatMessage],
        schema: type[T],
        max_tokens: int = 16000,
    ) -> LLMStructured[T]:
        model = model_for(task, self._settings)
        started = time.perf_counter()
        response = await self._call(
            self._client.beta.messages.parse,
            model,
            system,
            messages,
            max_tokens,
            output_format=schema,
        )
        if response.parsed_output is None:
            raise LLMError(f"{task}: no parsed output (stop_reason={response.stop_reason})")
        return LLMStructured(
            data=response.parsed_output, usage=self._usage(task, response, started)
        )

    async def _call(
        self,
        method: Any,
        model: str,
        system: str,
        messages: list[ChatMessage],
        max_tokens: int,
        **extra: Any,
    ) -> Any:
        kwargs: dict[str, Any] = {
            "model": model,
            "system": system,
            "messages": messages,
            "max_tokens": max_tokens,
            **extra,
        }
        if model in FALLBACK_MODELS:
            # on a policy refusal the api re-runs the request on a fallback model itself
            kwargs |= {"betas": [FALLBACK_BETA], "fallbacks": "default"}
        await check(self._budget)  # refuse before spending anything once the cap is reached
        try:
            response = await method(**kwargs)
        except TypeError as e:
            if "authentication" not in str(e):
                raise
            raise LLMError("no anthropic credentials: set ANTHROPIC_API_KEY in .env") from e
        except anthropic.APIConnectionError as e:
            raise LLMError(f"cannot reach anthropic: {e}") from e
        except anthropic.APIStatusError as e:
            raise LLMError(f"anthropic error {e.status_code}: {e.message}") from e
        usage = response.usage
        await self._budget.record(cost_usd(response.model, usage.input_tokens, usage.output_tokens))
        if response.stop_reason == "refusal":
            raise LLMRefusalError(f"model refused (model={response.model})")
        return response

    @staticmethod
    def _usage(task: LLMTask, response: Any, started: float) -> LLMUsage:
        tokens_in = response.usage.input_tokens
        tokens_out = response.usage.output_tokens
        usage = LLMUsage(
            task=task,
            model=response.model,  # the model that actually answered (may be a fallback)
            tokens_in=tokens_in,
            tokens_out=tokens_out,
            cost_usd=cost_usd(response.model, tokens_in, tokens_out),
            latency_ms=int((time.perf_counter() - started) * 1000),
        )
        logger.info(
            "llm task=%s model=%s in=%d out=%d cost=$%s %dms",
            usage.task,
            usage.model,
            usage.tokens_in,
            usage.tokens_out,
            usage.cost_usd,
            usage.latency_ms,
        )
        return usage
