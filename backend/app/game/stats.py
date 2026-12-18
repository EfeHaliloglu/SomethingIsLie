"""Oyuncu istatistikleri: kalibrasyon kovaları, mutasyon türüne göre kanma, seri."""

import uuid
from collections.abc import Iterable
from datetime import UTC, date, datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.game.scoring import is_fooled
from app.models import DailySet, Submission, UserStats


def bucket_of(confidence: int) -> str:
    """0-9 -> "0", 10-19 -> "10", ..., 90-100 -> "90"."""
    return str(min(confidence // 10, 9) * 10)


def compute_streak(played: Iterable[date], today: date) -> tuple[int, int]:
    """(güncel seri, en iyi seri). Bugün henüz oynanmadıysa dünkü seri hâlâ canlı sayılır."""
    days = set(played)
    best = run = 0
    prev: date | None = None
    for d in sorted(days):
        run = run + 1 if prev is not None and d - prev == timedelta(days=1) else 1
        best = max(best, run)
        prev = d
    start = today if today in days else today - timedelta(days=1)
    current = 0
    while start in days:
        current += 1
        start -= timedelta(days=1)
    return current, best


async def recompute_user_stats(session: AsyncSession, user_id: uuid.UUID) -> None:
    rows = (
        await session.execute(
            select(Submission, DailySet)
            .join(DailySet, DailySet.id == Submission.set_id)
            .where(Submission.user_id == user_id, Submission.score.is_not(None))
        )
    ).all()
    calibration: dict[str, list[int]] = {}
    mutations: dict[str, list[int]] = {}
    scores: list[float] = []
    caught = 0
    for sub, dset in rows:
        assert sub.score is not None
        scores.append(sub.score)
        fooled = is_fooled(sub.confidences, dset.lie_position)
        if not fooled:
            caught += 1
        for pos, conf in enumerate(sub.confidences, start=1):
            b = calibration.setdefault(bucket_of(conf), [0, 0])
            b[0] += 1
            b[1] += 1 if pos == dset.lie_position else 0
        lie_card = next((c for c in dset.cards if c.is_lie), None)
        if lie_card is not None and lie_card.mutation_type:
            m = mutations.setdefault(lie_card.mutation_type, [0, 0])
            m[0] += 1
            m[1] += 1 if fooled else 0

    values: dict[str, Any] = {
        "games_scored": len(scores),
        "avg_score": round(sum(scores) / len(scores), 2) if scores else None,
        "best_score": max(scores) if scores else None,
        "lies_caught": caught,
        "calibration": calibration,
        "mutations": mutations,
        "updated_at": datetime.now(UTC),
    }
    stmt = insert(UserStats).values(user_id=user_id, **values)
    await session.execute(
        stmt.on_conflict_do_update(index_elements=[UserStats.user_id], set_=values)
    )
