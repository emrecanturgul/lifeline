from typing import Annotated

from fastapi import APIRouter, Depends, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.db import get_session
from app.schemas.health import HealthStatus
from app.services import health as health_service

router = APIRouter(tags=["meta"])


@router.get("/health")
async def health(
    session: Annotated[AsyncSession, Depends(get_session)], response: Response
) -> HealthStatus:
    result = await health_service.get_health(session)
    if result.db != "ok":
        response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
    return result
