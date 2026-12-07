"""Local llm through ollama's native chat api. Free; useful for development runs.

Structured output uses ollama's `format` (a json schema) and is validated with pydantic.
Small local models are weaker than claude, so treat results as a smoke test, not a quality bar.
"""

import json
import logging
import time
from decimal import Decimal
from typing import Any

import httpx
from pydantic import BaseModel, ValidationError

from app.ai.llm.types import (
    ChatMessage,
    LLMError,
    LLMStructured,
    LLMTask,
    LLMText,
    LLMUsage,
)
from app.core.config import Settings

logger = logging.getLogger(__name__)

STRUCTURED_HINT = (
    "\n\nAnswer with a single JSON object that matches this JSON schema exactly. "
    "No prose before or after it.\n{schema}"
)


class OllamaGateway:
    def __init__(self, settings: Settings, client: httpx.AsyncClient | None = None) -> None:
        self._model = settings.ollama_model
        self._client = client or httpx.AsyncClient(base_url=settings.ollama_url, timeout=180.0)

    async def complete(
        self, task: LLMTask, system: str, messages: list[ChatMessage], max_tokens: int = 16000
    ) -> LLMText:
        data, usage = await self._chat(task, system, messages, max_tokens)
        return LLMText(text=data["message"]["content"], usage=usage)

    async def structured[T: BaseModel](
        self,
        task: LLMTask,
        system: str,
        messages: list[ChatMessage],
        schema: type[T],
        max_tokens: int = 16000,
    ) -> LLMStructured[T]:
        json_schema = schema.model_json_schema()
        system = system + STRUCTURED_HINT.format(schema=json.dumps(json_schema))
        last_error: Exception | None = None
        for _ in range(2):  # small models sometimes slip; one retry is cheap locally
            data, usage = await self._chat(task, system, messages, max_tokens, fmt=json_schema)
            try:
                return LLMStructured(
                    data=schema.model_validate_json(data["message"]["content"]), usage=usage
                )
            except ValidationError as e:
                last_error = e
                logger.warning("ollama %s: invalid %s, retrying", task, schema.__name__)
        raise LLMError(f"ollama {task}: output did not match {schema.__name__}: {last_error}")

    async def _chat(
        self,
        task: LLMTask,
        system: str,
        messages: list[ChatMessage],
        max_tokens: int,
        fmt: dict[str, Any] | None = None,
    ) -> tuple[dict[str, Any], LLMUsage]:
        body: dict[str, Any] = {
            "model": self._model,
            "messages": [{"role": "system", "content": system}, *messages],
            "stream": False,
            "options": {"num_predict": min(max_tokens, 2048), "temperature": 0.4},
        }
        if fmt is not None:
            body["format"] = fmt
        started = time.perf_counter()
        try:
            response = await self._client.post("/api/chat", json=body)
            response.raise_for_status()
        except httpx.HTTPError as e:
            raise LLMError(f"ollama unreachable or failed ({self._model}): {e}") from e
        data = response.json()
        usage = LLMUsage(
            task=task,
            model=f"ollama/{self._model}",
            tokens_in=int(data.get("prompt_eval_count", 0)),
            tokens_out=int(data.get("eval_count", 0)),
            cost_usd=Decimal(0),
            latency_ms=int((time.perf_counter() - started) * 1000),
        )
        logger.info(
            "llm task=%s model=%s in=%d out=%d cost=$0 %dms",
            task,
            usage.model,
            usage.tokens_in,
            usage.tokens_out,
            usage.latency_ms,
        )
        return data, usage
