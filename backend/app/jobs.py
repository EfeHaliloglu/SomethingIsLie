"""Zamanlanmış işler. Hepsi tekrar çalıştırılabilir (idempotent); saat parametre olarak gelir."""

import logging
from datetime import datetime, timedelta

from sqlalchemy import delete, exists, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.alerts import send_alert
from app.config import Settings
from app.game.calendar import game_date, is_revealed
from app.game.reveal import reveal_set
from app.models import (
    DEFAULT_EDITION,
    CardReport,
    FriendTable,
    FriendTableMember,
    GenerationRun,
    Guest,
    RefreshToken,
    SetStatus,
    Submission,
)
from app.models.game import DailySet

log = logging.getLogger("gy.jobs")
MIN_APPROVED_RESERVE = 3


async def publish_and_reveal(session: AsyncSession, now: datetime) -> dict[str, int]:
    """09.00 işi: açılış saati geçmiş setleri açar, bugünün setini `published` yapar."""
    today = game_date(now)
    revealed = 0
    rows = (
        await session.execute(
            select(DailySet.id, DailySet.publish_date).where(
                DailySet.revealed_at.is_(None),
                DailySet.status.in_([SetStatus.APPROVED.value, SetStatus.PUBLISHED.value]),
                DailySet.publish_date <= today,
            )
        )
    ).all()
    for set_id, d in rows:
        if is_revealed(d, now) and await reveal_set(session, set_id, now):
            revealed += 1
    result = await session.execute(
        update(DailySet)
        .where(DailySet.publish_date == today, DailySet.status == SetStatus.APPROVED.value)
        .values(status=SetStatus.PUBLISHED.value)
    )
    await session.commit()
    published = int(getattr(result, "rowcount", 0) or 0)
    log.info("09.00 işi: %d set açıldı, %d set yayında", revealed, published)
    return {"revealed": revealed, "published": published}


async def approved_reserve(
    session: AsyncSession, now: datetime, lang: str = DEFAULT_EDITION
) -> int:
    return int(
        await session.scalar(
            select(func.count())
            .select_from(DailySet)
            .where(
                DailySet.lang == lang,
                DailySet.publish_date > game_date(now),
                DailySet.status == SetStatus.APPROVED.value,
            )
        )
        or 0
    )


async def check_reserve(session: AsyncSession, settings: Settings, now: datetime) -> int:
    """Etkin her baskı için yedeği denetler; en düşük yedeği döner."""
    lowest: int | None = None
    for lang in settings.editions:
        n = await approved_reserve(session, now, lang)
        if n < MIN_APPROVED_RESERVE:
            await send_alert(
                settings,
                f"Günün Yalanı [{lang}]: yedekte yalnızca {n} onaylı set var "
                f"(en az {MIN_APPROVED_RESERVE}). Admin panelinden taslakları onaylayın.",
            )
        lowest = n if lowest is None else min(lowest, n)
    return lowest or 0


async def report_failed_run(settings: Settings, run: GenerationRun) -> None:
    if run.status in ("failed", "partial"):
        await send_alert(
            settings,
            f"Günün Yalanı: üretim hattı '{run.status}' bitti "
            f"({run.sets_created} set üretildi). Ayrıntı: /admin, çalışma {run.id}.",
        )


GUEST_RETENTION = timedelta(days=365)
REPORT_RETENTION = timedelta(days=365)
TOKEN_GRACE = timedelta(days=30)


async def purge_stale_data(session: AsyncSession, now: datetime) -> dict[str, int]:
    """Aydınlatma metnindeki saklama sürelerini uygular (docs/KVKK.md, bölüm 6)."""
    cutoff = now - GUEST_RETENTION
    recent_play = exists().where(Submission.guest_id == Guest.id, Submission.submitted_at > cutoff)
    guests = await session.execute(delete(Guest).where(Guest.created_at < cutoff, ~recent_play))
    reports = await session.execute(
        delete(CardReport).where(
            CardReport.status != "open", CardReport.created_at < now - REPORT_RETENTION
        )
    )
    tokens = await session.execute(
        delete(RefreshToken).where(RefreshToken.expires_at < now - TOKEN_GRACE)
    )
    has_member = exists().where(FriendTableMember.table_id == FriendTable.id)
    tables = await session.execute(delete(FriendTable).where(~has_member))
    await session.commit()
    result = {
        "guests": int(getattr(guests, "rowcount", 0) or 0),
        "reports": int(getattr(reports, "rowcount", 0) or 0),
        "refresh_tokens": int(getattr(tokens, "rowcount", 0) or 0),
        "empty_tables": int(getattr(tables, "rowcount", 0) or 0),
    }
    log.info("Saklama süresi temizliği: %s", result)
    return result
