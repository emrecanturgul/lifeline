from collections.abc import AsyncIterator

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

_settings = get_settings()
# serverless instances come and go: open a connection per request instead of pooling
_pool = {"poolclass": NullPool} if _settings.environment == "prod" else {"pool_pre_ping": True}

engine = create_async_engine(_settings.database_url, connect_args={"ssl": "require"}, **_pool)

SessionLocal = async_sessionmaker(engine, expire_on_commit=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    """FastAPI dependency: one session per request."""
    async with SessionLocal() as session:
        yield session
