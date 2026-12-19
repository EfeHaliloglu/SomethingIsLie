"""Başlangıç setleri: yapı doğrulaması ve yükleme (Türkçe ve İngilizce baskı)."""

from datetime import UTC, date, datetime

from sqlalchemy import func, select

from app.content.seed import load_seed, load_seed_file
from app.models import Card, DailySet, Source


def test_seed_file_is_valid_and_styled_uniformly() -> None:
    sets = load_seed_file()
    assert [s.get("lang", "tr") for s in sets] == ["tr"] * 7 + ["en"] * 7
    positions = [s["lie_position"] for s in sets[:7]]
    assert len(set(positions)) >= 4, "yalan hep aynı yerde olmamalı"
    for s in sets:
        for c in s["cards"]:
            assert 120 <= len(c["text"]) <= 190, c["text"]
            assert c["source"]["url"].startswith("https://en.wikipedia.org/w/index.php?")
            assert str(c["source"]["oldid"]) in c["source"]["url"]
        lie = s["cards"][s["lie_position"] - 1]
        truths = [c for c in s["cards"] if not c["is_lie"]]
        avg = sum(len(c["text"]) for c in truths) / 4
        assert abs(len(lie["text"]) - avg) < 30, "yalan biçiminden belli olmamalı"


def test_english_edition_rests_on_the_same_evidence() -> None:
    """İngilizce kartlar çeviri değil yeniden yazım; ama kanıt (kaynak, alıntı) ve yalan aynı."""
    sets = load_seed_file()
    for tr, en in zip(sets[:7], sets[7:], strict=True):
        assert en["lie_position"] == tr["lie_position"]
        for a, b in zip(tr["cards"], en["cards"], strict=True):
            assert (a["source"], a["source_quote"], a["category"], a["is_lie"]) == (
                b["source"],
                b["source_quote"],
                b["category"],
                b["is_lie"],
            )
            assert a.get("mutation_type") == b.get("mutation_type")
            assert (
                b["text"].isascii()
                or "Topkapı" in b["text"]
                or "Göbekli" in b["text"]
                or ("yoğurt" in b["text"])
            ), b["text"]


async def test_load_seed_is_idempotent(session) -> None:  # type: ignore[no-untyped-def]
    sets = load_seed_file()
    added = await load_seed(session, sets, date(2026, 12, 15))
    assert len(added) == 14
    assert await load_seed(session, sets, date(2026, 12, 15)) == []
    assert await session.scalar(select(func.count()).select_from(DailySet)) == 14
    assert await session.scalar(select(func.count()).select_from(Card)) == 70
    for lang in ("tr", "en"):
        numbers = (
            await session.scalars(
                select(DailySet.number).where(DailySet.lang == lang).order_by(DailySet.number)
            )
        ).all()
        assert list(numbers) == [1, 2, 3, 4, 5, 6, 7]
    # İki baskı aynı sabitlenmiş kaynakları paylaşır.
    assert await session.scalar(select(func.count()).select_from(Source)) == 35


async def test_seeded_set_is_playable_end_to_end(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await load_seed(session, load_seed_file(), date(2026, 12, 18))
    r = await client.get("/api/v1/sets/today")
    assert r.status_code == 200 and r.json()["number"] == 1
    await client.post("/api/v1/guests")
    sub = await client.post(
        "/api/v1/sets/today/submission", json={"confidences": [10, 10, 60, 10, 10]}
    )
    assert sub.status_code == 201
    clock.set(datetime(2026, 12, 19, 6, 0, tzinfo=UTC))
    opened = (await client.get("/api/v1/sets/2026-12-18")).json()
    assert opened["lie_position"] == 3
    assert opened["submission"]["score"] == 90.0
    assert "Baykal" in opened["cards"][2]["true_text"]
    english = (await client.get("/api/v1/sets/2026-12-18", params={"lang": "en"})).json()
    assert english["lie_position"] == 3
    assert "seventh-largest" in english["cards"][2]["true_text"]
