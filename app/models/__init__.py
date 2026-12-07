# import every model here so Base.metadata (and alembic autogenerate) sees it
from app.models.analysis import MessageAnalysis, PatternMastery
from app.models.base import Base
from app.models.curriculum import Chapter, Pattern
from app.models.profile import Profile
from app.models.story import Message, Scene

__all__ = [
    "Base",
    "Chapter",
    "Message",
    "MessageAnalysis",
    "Pattern",
    "PatternMastery",
    "Profile",
    "Scene",
]
