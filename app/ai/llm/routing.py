from app.ai.llm.types import LLMTask
from app.core.config import Settings

STRONG_TASKS: frozenset[LLMTask] = frozenset({"character", "dressing", "feedback"})


def model_for(task: LLMTask, settings: Settings) -> str:
    """Cheap tasks -> small model, story work -> strong model (unless the dev cost guard is on)."""
    if settings.llm_force_cheap or task not in STRONG_TASKS:
        return settings.llm_model_cheap
    return settings.llm_model_strong
