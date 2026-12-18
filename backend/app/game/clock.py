"""Saat bağımlılığı: testler `app.dependency_overrides[get_now]` ile zamanı sabitler."""

from datetime import datetime
from typing import Annotated

from fastapi import Depends

from app.game.calendar import utcnow


def get_now() -> datetime:
    return utcnow()


NowDep = Annotated[datetime, Depends(get_now)]
