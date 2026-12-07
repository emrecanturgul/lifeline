from functools import lru_cache
from typing import Literal
from urllib.parse import urlparse

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    """Application settings, read from environment variables and `.env`."""

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    app_name: str = "lifeline"
    environment: str = "dev"

    # supabase
    supabase_url: str
    supabase_publishable_key: SecretStr
    supabase_secret_key: SecretStr
    supabase_db_password: SecretStr
    supabase_db_host: str
    supabase_db_port: int = 5432
    supabase_db_name: str = "postgres"

    # llm (key optional so the app boots without it; calls fail clearly until it is set)
    anthropic_api_key: SecretStr | None = None
    llm_provider: Literal["anthropic", "fake"] = "anthropic"  # fake = offline, no key needed
    llm_model_strong: str = "claude-opus-5-5"  # story, dressing, feedback
    llm_model_cheap: str = "claude-haiku-5-5"  # analysis, judging
    llm_force_cheap: bool = True  # dev cost guard: route every task to the cheap model
    llm_timeout_s: float = 60.0
    llm_max_retries: int = 2

    # observability (optional, deferred)
    langfuse_public_key: str | None = None
    langfuse_secret_key: SecretStr | None = None
    langfuse_host: str = "https://cloud.langfuse.com"

    @property
    def supabase_project_ref(self) -> str:
        return urlparse(self.supabase_url).hostname.split(".")[0]

    @property
    def database_url(self) -> URL:
        """Async SQLAlchemy URL for the Supabase session pooler (password is escaped safely)."""
        return URL.create(
            drivername="postgresql+asyncpg",
            username=f"postgres.{self.supabase_project_ref}",
            password=self.supabase_db_password.get_secret_value(),
            host=self.supabase_db_host,
            port=self.supabase_db_port,
            database=self.supabase_db_name,
        )


@lru_cache
def get_settings() -> Settings:
    return Settings()
