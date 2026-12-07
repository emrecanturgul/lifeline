from functools import cache
from pathlib import Path
from string import Template

PROMPTS_DIR = Path(__file__).resolve().parent


class PromptNotFoundError(FileNotFoundError):
    pass


@cache
def _read(name: str, version: int) -> str:
    path = PROMPTS_DIR / f"{name}_v{version}.md"
    if not path.is_file():
        raise PromptNotFoundError(f"prompt {name} v{version} not found at {path.name}")
    return path.read_text(encoding="utf-8")


def load_prompt(name: str, version: int, **variables: object) -> str:
    """Load `app/ai/prompts/{name}_v{version}.md` and fill `$placeholders`.

    `string.Template` is used (not str.format) so json braces in prompts need no escaping.
    A missing variable raises KeyError instead of silently sending a broken prompt.
    """
    return Template(_read(name, version)).substitute(variables)
