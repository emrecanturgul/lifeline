from functools import lru_cache

from app.ai.llm.anthropic_gateway import AnthropicGateway
from app.ai.llm.gateway import LLMGateway
from app.core.config import get_settings


@lru_cache
def get_llm() -> LLMGateway:
    """FastAPI dependency / service entry point for the llm gateway."""
    settings = get_settings()
    if settings.llm_provider == "fake":
        from app.ai.llm.fake import FakeGateway

        return FakeGateway()
    if settings.llm_provider == "ollama":
        from app.ai.llm.ollama_gateway import OllamaGateway

        return OllamaGateway(settings)
    return AnthropicGateway(settings)


__all__ = ["LLMGateway", "get_llm"]
