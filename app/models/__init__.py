# import every model module here so Base.metadata (and alembic autogenerate) sees it
from app.models.base import Base

__all__ = ["Base"]
