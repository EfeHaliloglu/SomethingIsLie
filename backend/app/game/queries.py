"""Ortak sorgular. Görünürlük kuralı tek yerde: oynanabilir durum + yayın günü gelmiş olmalı."""

from datetime import date, datetime

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.game.calendar import game_date
from app.models import DEFAULT_EDITION, PLAYABLE_STATUSES, DailySet


async def get_visible_set(
    session: AsyncSession, d: date, now: datetime, lang: str = DEFAULT_EDITION
) -> DailySet | None:
    if d > game_date(now):
        return None
    return await session.scalar(
        select(DailySet).where(
            DailySet.lang == lang,
            DailySet.publish_date == d,
            DailySet.status.in_(PLAYABLE_STATUSES),
        )
    )
