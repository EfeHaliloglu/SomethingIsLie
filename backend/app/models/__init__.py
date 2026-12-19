"""SQLAlchemy modelleri. Alembic autogenerate için tüm modeller buradan içe aktarılır."""

from app.models.auth import ApiKey, Guest, RefreshToken, Role, User
from app.models.base import Base
from app.models.content import GenerationRun
from app.models.game import (
    DEFAULT_EDITION,
    EDITIONS,
    PLAYABLE_STATUSES,
    Card,
    CardReport,
    DailySet,
    MutationType,
    SetStats,
    SetStatus,
    Source,
    Submission,
    UserStats,
)
from app.models.social import FriendTable, FriendTableMember

__all__ = [
    "DEFAULT_EDITION",
    "EDITIONS",
    "PLAYABLE_STATUSES",
    "ApiKey",
    "Base",
    "Card",
    "CardReport",
    "DailySet",
    "FriendTable",
    "FriendTableMember",
    "GenerationRun",
    "Guest",
    "MutationType",
    "RefreshToken",
    "Role",
    "SetStats",
    "SetStatus",
    "Source",
    "Submission",
    "User",
    "UserStats",
]
