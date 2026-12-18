"""Açılış işi: tekrar çalıştırılabilirlik, puanlar, set istatistikleri, misafir taşıma."""

from datetime import UTC, date, datetime

from sqlalchemy import select

from app.game.reveal import reveal_set
from app.models import SetStats, Submission, UserStats
from tests.conftest import PASSWORD, make_set

D = date(2026, 12, 18)
BEFORE = datetime(2026, 12, 19, 5, 59, tzinfo=UTC)
AFTER = datetime(2026, 12, 19, 6, 0, tzinfo=UTC)


async def _play(make_client, confidences: list[int]):  # type: ignore[no-untyped-def]
    c = await make_client()
    await c.post("/api/v1/guests")
    r = await c.post("/api/v1/sets/today/submission", json={"confidences": confidences})
    assert r.status_code == 201
    return c


async def test_reveal_waits_for_nine_and_is_idempotent(make_client, session, clock) -> None:  # type: ignore[no-untyped-def]
    dset = await make_set(session, D, lie_position=3)
    await _play(make_client, [10, 10, 60, 10, 10])  # yakaladı: 90
    await _play(make_client, [60, 10, 10, 10, 10])  # kandı: 40
    await _play(make_client, [20, 20, 20, 20, 20])  # beraberlik: kanmadı, 60

    assert await reveal_set(session, dset.id, BEFORE) is False
    assert await reveal_set(session, dset.id, AFTER) is True
    assert await reveal_set(session, dset.id, AFTER) is False

    scores = sorted((await session.scalars(select(Submission.score))).all())
    assert scores == [40.0, 60.0, 90.0]
    stats = await session.get(SetStats, dset.id)
    assert stats is not None
    assert stats.players == 3
    assert stats.fooled_rate == round(1 / 3, 4)
    assert stats.avg_score == round(190 / 3, 2)
    assert stats.most_suspected_truth_position == 1


async def test_guest_history_moves_to_new_account(make_client, session, clock) -> None:  # type: ignore[no-untyped-def]
    dset = await make_set(session, D, lie_position=3)
    c = await _play(make_client, [10, 10, 60, 10, 10])
    await reveal_set(session, dset.id, AFTER)

    r = await c.post("/api/v1/auth/register", json={"username": "ayse", "password": PASSWORD})
    assert r.status_code == 201
    sub = await session.scalar(select(Submission))
    assert sub is not None
    await session.refresh(sub)
    assert sub.guest_id is None and str(sub.user_id) == r.json()["user"]["id"]
    stats = await session.get(UserStats, sub.user_id)
    assert stats is not None and stats.games_scored == 1 and stats.lies_caught == 1
