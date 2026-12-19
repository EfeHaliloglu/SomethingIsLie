"""Zamanlanmış işler: açılış/yayın, yedek uyarısı, zamanlayıcı tanımları."""

from datetime import UTC, date, datetime

from app.config import get_settings
from app.jobs import check_reserve, publish_and_reveal
from app.models import DailySet
from tests.conftest import make_set

NINE_AM_19 = datetime(2026, 12, 19, 6, 0, 5, tzinfo=UTC)


async def test_nine_am_job_reveals_yesterday_and_publishes_today(session) -> None:  # type: ignore[no-untyped-def]
    y = await make_set(session, date(2026, 12, 18), number=1)
    t = await make_set(session, date(2026, 12, 19), number=2)
    f = await make_set(session, date(2026, 12, 20), number=3)

    first = await publish_and_reveal(session, NINE_AM_19)
    assert first == {"revealed": 1, "published": 1}
    again = await publish_and_reveal(session, NINE_AM_19)
    assert again == {"revealed": 0, "published": 0}

    for obj in (y, t, f):
        await session.refresh(obj)
    assert y.status == "revealed" and y.revealed_at is not None
    assert t.status == "published" and t.revealed_at is None
    assert f.status == "approved"


async def test_reserve_alert_when_fewer_than_three(session, caplog) -> None:  # type: ignore[no-untyped-def]
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    await make_set(session, date(2026, 12, 19), number=1)
    await make_set(session, date(2026, 12, 20), number=2, status="draft")
    with caplog.at_level("WARNING", logger="gy.alerts"):
        n = await check_reserve(session, get_settings(), now)
    assert n == 1
    assert "yalnızca 1 onaylı set" in caplog.text

    await make_set(session, date(2026, 12, 21), number=3)
    await make_set(session, date(2026, 12, 22), number=4)
    caplog.clear()
    with caplog.at_level("WARNING", logger="gy.alerts"):
        assert await check_reserve(session, get_settings(), now) == 3
    assert caplog.text == ""


def test_scheduler_jobs_use_istanbul_time(app) -> None:  # type: ignore[no-untyped-def]
    from app.scheduler import build_scheduler

    sched = build_scheduler()
    jobs = {j.id: j for j in sched.get_jobs()}
    assert set(jobs) == {"publish", "reserve", "weekly_generation", "purge"}
    assert str(jobs["publish"].trigger.timezone) == "Europe/Istanbul"
    assert "hour='9'" in str(jobs["publish"].trigger)
    assert "day_of_week='sun'" in str(jobs["weekly_generation"].trigger)
    assert DailySet.__tablename__ == "daily_sets"


async def test_purge_applies_retention(session) -> None:  # type: ignore[no-untyped-def]
    import uuid
    from datetime import timedelta

    from sqlalchemy import func, select

    from app.jobs import purge_stale_data
    from app.models import Guest, Submission

    now = datetime(2027, 12, 20, 12, 0, tzinfo=UTC)
    old = now - timedelta(days=400)
    dset = await make_set(session, date(2026, 12, 1), number=1)
    stale = Guest(token_hash=uuid.uuid4().hex, created_at=old)
    active = Guest(token_hash=uuid.uuid4().hex, created_at=old)
    fresh = Guest(token_hash=uuid.uuid4().hex, created_at=now - timedelta(days=10))
    session.add_all([stale, active, fresh])
    await session.flush()
    session.add(
        Submission(
            set_id=dset.id,
            guest_id=active.id,
            confidences=[20, 20, 20, 20, 20],
            submitted_at=now - timedelta(days=30),
        )
    )
    await session.commit()

    result = await purge_stale_data(session, now)
    assert result["guests"] == 1
    left = set((await session.scalars(select(Guest.id))).all())
    assert left == {active.id, fresh.id}
    assert await session.scalar(select(func.count()).select_from(Submission)) == 1


async def test_purge_removes_memberless_tables(session) -> None:  # type: ignore[no-untyped-def]
    from sqlalchemy import select

    from app.jobs import purge_stale_data
    from app.models import FriendTable, FriendTableMember, User

    user = User(username="ayse", password_hash="x")
    session.add(user)
    await session.flush()
    kept = FriendTable(code="AAAAAAAA", name="dolu", owner_id=user.id)
    empty = FriendTable(code="BBBBBBBB", name="boş", owner_id=None)
    session.add_all([kept, empty])
    await session.flush()
    session.add(FriendTableMember(table_id=kept.id, user_id=user.id))
    await session.commit()

    result = await purge_stale_data(session, datetime(2026, 12, 20, tzinfo=UTC))
    assert result["empty_tables"] == 1
    assert (await session.scalars(select(FriendTable.code))).all() == ["AAAAAAAA"]
