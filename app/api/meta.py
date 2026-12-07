from typing import Annotated

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings

router = APIRouter(tags=["meta"])


@router.get("/")
async def root(settings: Annotated[Settings, Depends(get_settings)]) -> dict[str, str]:
    return {"app": settings.app_name, "env": settings.environment}
