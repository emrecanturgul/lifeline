from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI

from app.api import health, meta, profiles, story
from app.core.access import install_access_code
from app.core.config import get_settings
from app.core.db import engine
from app.core.errors import register_error_handlers


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()  # close pooled db connections on shutdown


def create_app() -> FastAPI:
    settings = get_settings()
    prod = settings.environment == "prod"
    app = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        docs_url=None if prod else "/docs",
        redoc_url=None,
        openapi_url=None if prod else "/openapi.json",
    )
    app.include_router(meta.router)
    app.include_router(health.router)
    app.include_router(profiles.router)
    app.include_router(story.router)
    register_error_handlers(app)
    install_access_code(app, settings)
    return app


app = create_app()
