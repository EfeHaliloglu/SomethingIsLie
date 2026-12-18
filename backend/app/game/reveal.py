"""Açılış işi: puanlar, set istatistikleri ve oyuncu istatistikleri. Tekrar çalıştırılabilir."""

from datetime import datetime

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.game.calendar import is_revealed
from app.game.scoring import brier_score, is_fooled
from app.game.stats import recompute_user_stats
from app.models import DailySet, SetStats, SetStatus, Submission


async def reveal_set(session: AsyncSession, set_id: object, now: datetime) -> bool:
    """Seti açar. Zaten açılmışsa ya da açılış saati gelmediyse False döner. Commit eder."""
    dset = await session.scalar(select(DailySet).where(DailySet.id == set_id).with_for_update())
    if dset is None or dset.revealed_at is not None or not is_revealed(dset.publish_date, now):
        await (
            session.commit()
        )  # FOR UPDATE kilidini bırak; rollback çağıranın nesnelerini bayatlatır
        return False

    subs = list(await session.scalars(select(Submission).where(Submission.set_id == dset.id)))
    lie = dset.lie_position
    for sub in subs:
        sub.score = brier_score(sub.confidences, lie)

    n = len(subs)
    avg_conf = [round(sum(s.confidences[i] for s in subs) / n, 2) if n else 0.0 for i in range(5)]
    truths = [i for i in range(5) if i + 1 != lie]
    suspected = max(truths, key=lambda i: avg_conf[i]) + 1 if n else None
    dwell_subs = [s.dwell_ms for s in subs if s.dwell_ms]
    avg_dwell = (
        [round(sum(d[i] for d in dwell_subs) / len(dwell_subs), 1) for i in range(5)]
        if dwell_subs
        else None
    )
    values = {
        "players": n,
        "fooled_rate": round(sum(is_fooled(s.confidences, lie) for s in subs) / n, 4)
        if n
        else None,
        "avg_score": round(sum(s.score or 0 for s in subs) / n, 2) if n else None,
        "avg_confidences": avg_conf,
        "most_suspected_truth_position": suspected,
        "avg_dwell_ms": avg_dwell,
        "computed_at": now,
    }
    await session.execute(
        insert(SetStats)
        .values(set_id=dset.id, **values)
        .on_conflict_do_update(index_elements=[SetStats.set_id], set_=values)
    )
    await session.flush()
    for user_id in {s.user_id for s in subs if s.user_id is not None}:
        await recompute_user_stats(session, user_id)

    dset.status = SetStatus.REVEALED.value
    dset.revealed_at = now
    await session.commit()
    return True


async def ensure_revealed(session: AsyncSession, dset: DailySet, now: datetime) -> None:
    """Açılış saati geçmiş ama işlenmemiş bir set gelirse (zamanlayıcı gecikmiş) hemen işle."""
    if dset.revealed_at is None and is_revealed(dset.publish_date, now):
        await reveal_set(session, dset.id, now)
        await session.refresh(dset)
