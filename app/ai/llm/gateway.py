from typing import Protocol

from pydantic import BaseModel

from app.ai.llm.types import ChatMessage, LLMStructured, LLMTask, LLMText


class LLMGateway(Protocol):
    """The only door to an llm. Services depend on this, never on a provider sdk."""

    async def complete(
        self, task: LLMTask, system: str, messages: list[ChatMessage], max_tokens: int = 16000
    ) -> LLMText: ...

    async def structured[T: BaseModel](
        self,
        task: LLMTask,
        system: str,
        messages: list[ChatMessage],
        schema: type[T],
        max_tokens: int = 16000,
    ) -> LLMStructured[T]: ...
