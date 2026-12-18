"""Misafir geçmişini kayıt olan kullanıcıya taşır."""

import uuid

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.game.stats import recompute_user_stats
from app.models import CardReport, Submission


async def merge_guest_history(
    session: AsyncSession, guest_id: uuid.UUID, user_id: uuid.UUID
) -> None:
    """Yeni kullanıcının henüz gönderimi olmadığı için çakışma olmaz. Çağıran commit eder."""
    await session.execute(
        update(Submission)
        .where(Submission.guest_id == guest_id)
        .values(user_id=user_id, guest_id=None)
    )
    await session.execute(
        update(CardReport)
        .where(CardReport.guest_id == guest_id)
        .values(user_id=user_id, guest_id=None)
    )
    await session.flush()
    await recompute_user_stats(session, user_id)
