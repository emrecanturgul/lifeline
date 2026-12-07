from functools import lru_cache

from app.ai.llm.anthropic_gateway import AnthropicGateway
from app.ai.llm.gateway import LLMGateway
from app.core.config import get_settings


@lru_cache
def get_llm() -> LLMGateway:
    """FastAPI dependency / service entry point for the llm gateway."""
    return AnthropicGateway(get_settings())


__all__ = ["LLMGateway", "get_llm"]
