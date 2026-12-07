import logging

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories import health as health_repo
from app.schemas.health import HealthStatus

logger = logging.getLogger(__name__)


async def get_health(session: AsyncSession) -> HealthStatus:
    try:
        db_ok = await health_repo.ping(session)
    except Exception:
        logger.exception("database ping failed")
        db_ok = False
    return HealthStatus(status="ok" if db_ok else "degraded", db="ok" if db_ok else "error")
