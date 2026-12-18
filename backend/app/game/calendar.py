"""Oyun takvimi. Bir set D günü 09.00'dan D+1 günü 09.00'a kadar oynanır (Europe/Istanbul)."""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

TZ = ZoneInfo("Europe/Istanbul")
PUBLISH_TIME = time(9, 0)


def utcnow() -> datetime:
    return datetime.now(UTC)


def game_date(now: datetime) -> date:
    local = now.astimezone(TZ)
    if local.time() < PUBLISH_TIME:
        return local.date() - timedelta(days=1)
    return local.date()


def publish_at(d: date) -> datetime:
    return datetime.combine(d, PUBLISH_TIME, tzinfo=TZ).astimezone(UTC)


def reveal_at(d: date) -> datetime:
    return publish_at(d + timedelta(days=1))


def is_revealed(d: date, now: datetime) -> bool:
    return now >= reveal_at(d)
