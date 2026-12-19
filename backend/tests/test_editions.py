"""İçerik baskıları (tr/en): uçlar, gönderimler, sıralama, paylaşım, yedek ve üretim hattı."""

import random
from datetime import UTC, date, datetime

from sqlalchemy import select

from app.game.reveal import reveal_set
from tests.conftest import bearer, make_set, register

D = date(2026, 12, 18)
AFTER = datetime(2026, 12, 19, 7, 0, tzinfo=UTC)


async def test_today_is_per_edition(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, D, number=40, lie_position=2)
    await make_set(session, D, number=1, lie_position=4, lang="en")

    tr = (await client.get("/api/v1/sets/today")).json()
    en = (await client.get("/api/v1/sets/today", params={"lang": "en"})).json()
    assert (tr["lang"], tr["number"]) == ("tr", 40)
    assert (en["lang"], en["number"]) == ("en", 1)
    assert (await client.get("/api/v1/sets/today", params={"lang": "de"})).status_code == 422

    archive = (await client.get("/api/v1/sets", params={"lang": "en"})).json()
    assert [i["number"] for i in archive["items"]] == [1]


async def test_edition_without_set_is_404(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, D)
    r = await client.get("/api/v1/sets/today", params={"lang": "en"})
    assert r.status_code == 404


async def test_player_can_play_both_editions(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, D, lie_position=2)
    await make_set(session, D, lie_position=4, lang="en", number=1)
    await client.post("/api/v1/guests")
    body = {"confidences": [20, 20, 20, 20, 20]}
    assert (await client.post("/api/v1/sets/today/submission", json=body)).status_code == 201
    r = await client.post("/api/v1/sets/today/submission", params={"lang": "en"}, json=body)
    assert r.status_code == 201
    again = await client.post("/api/v1/sets/today/submission", params={"lang": "en"}, json=body)
    assert again.status_code == 409


async def test_unrevealed_edition_still_hides_answers(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, D, lang="en", number=1)
    for path in ("/api/v1/sets/today", f"/api/v1/sets/{D.isoformat()}"):
        text = (await client.get(path, params={"lang": "en"})).text
        assert "is_lie" not in text and "SIZMAMALI" not in text and "lie_position" not in text


async def test_table_counts_one_score_per_day(make_client, session, clock) -> None:  # type: ignore[no-untyped-def]
    tr = await make_set(session, D, lie_position=3)
    en = await make_set(session, D, lie_position=1, lang="en", number=1)
    c = await make_client()
    c.headers.update(bearer((await register(c, "ayse"))["access_token"]))
    code = (await c.post("/api/v1/tables", json={"name": "ikidilli"})).json()["code"]
    await c.post("/api/v1/sets/today/submission", json={"confidences": [10, 10, 60, 10, 10]})
    await c.post(
        "/api/v1/sets/today/submission",
        params={"lang": "en"},
        json={"confidences": [100, 0, 0, 0, 0]},
    )
    clock.set(AFTER)
    for s in (tr, en):
        await reveal_set(session, s.id, AFTER)
    body = (await c.get(f"/api/v1/tables/{code}")).json()
    me = body["members"][0]
    assert body["revealed_sets"] == 2
    assert (me["total_score"], me["games"]) == (100.0, 1)  # 90 ve 100'den iyisi, tek gün

    history = (await c.get("/api/v1/me/stats")).json()["history"]
    assert sorted(h["lang"] for h in history) == ["en", "tr"]
    assert (await c.get("/api/v1/me/stats")).json()["current_streak"] == 1


async def test_share_page_speaks_the_edition(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, D, lang="en", number=7)
    await client.post("/api/v1/guests")
    sub = (
        await client.post(
            "/api/v1/sets/today/submission",
            params={"lang": "en"},
            json={"confidences": [20, 20, 20, 20, 20]},
        )
    ).json()
    page = await client.get(f"/api/v1/share/{D.isoformat()}/{sub['id']}")
    assert page.status_code == 200
    assert 'lang="en"' in page.text and "Lie of the Day #7" in page.text
    assert "?lang=en" in page.text
    img = await client.get(f"/api/v1/share/{D.isoformat()}/{sub['id']}.png")
    assert img.status_code == 200 and img.headers["content-type"] == "image/png"
    wrong_day = await client.get(f"/api/v1/share/2026-12-17/{sub['id']}")
    assert wrong_day.status_code == 404


async def test_reserve_is_checked_per_enabled_edition(session, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from app import jobs
    from app.config import get_settings

    sent: list[str] = []

    async def fake_alert(_settings, text: str) -> None:  # type: ignore[no-untyped-def]
        sent.append(text)

    monkeypatch.setattr(jobs, "send_alert", fake_alert)
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    for i in range(3):
        await make_set(session, date(2026, 12, 19 + i), number=100 + i)
    settings = get_settings().model_copy(update={"editions": ["tr", "en"]})
    assert await jobs.check_reserve(session, settings, now) == 0
    assert len(sent) == 1 and "[en]" in sent[0]

    sent.clear()
    tr_only = get_settings().model_copy(update={"editions": ["tr"]})
    assert await jobs.check_reserve(session, tr_only, now) == 3
    assert sent == []


async def test_english_generation_run(session) -> None:  # type: ignore[no-untyped-def]
    from app.content.pipeline import run_generation, start_run
    from app.models import DailySet
    from tests.test_pipeline import FakeWiki, happy_provider

    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    # Aynı tarihte Türkçe set var: İngilizce baskıyı engellemez, numaralar bağımsız.
    await make_set(session, date(2026, 12, 19), number=500)
    provider = happy_provider()
    run = await start_run(session, trigger="manual", lang="en")
    done = await run_generation(
        session, provider, FakeWiki(), run, 1, now=now, rng=random.Random(9)
    )
    assert done.status == "succeeded" and done.lang == "en"

    draft = await session.scalar(select(DailySet).where(DailySet.lang == "en"))
    assert draft is not None and draft.publish_date == date(2026, 12, 19) and draft.number == 1
    prompts = {step: prompt for step, _, prompt in provider.calls}
    assert "in English" in prompts["write_set"]
    assert "English statements" in prompts["solve"]
    assert "Turkish" not in prompts["write_set"]
