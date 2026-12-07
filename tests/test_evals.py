import pytest

from app.ai.llm import get_llm
from app.core.config import get_settings
from evals import run_evals

pytestmark = pytest.mark.anyio


async def test_eval_runner_produces_a_report_with_fake_llm(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("LLM_PROVIDER", "fake")
    get_settings.cache_clear()
    get_llm.cache_clear()
    try:
        report = await run_evals.run(limit=5)
    finally:
        monkeypatch.delenv("LLM_PROVIDER")
        get_settings.cache_clear()
        get_llm.cache_clear()

    assert report.patterns.tp > 0
    assert 0.0 <= report.patterns.recall() <= 1.0
    assert report.cost == 0
