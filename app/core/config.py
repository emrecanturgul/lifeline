from functools import lru_cache
from urllib.parse import urlparse

from pydantic import SecretStr
from sqlalchemy import URL
from pydantic_settings import BaseSettings, SettingsConfigDict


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

    # llm (optional until the llm gateway exists)
    anthropic_api_key: SecretStr | None = None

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
