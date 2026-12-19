"""İçerik hattı: kayıtlı LLM yanıtlarıyla (gerçek API'ye gitmez) uçtan uca."""

import random
import re
from dataclasses import dataclass
from datetime import UTC, date, datetime

import pytest
from sqlalchemy import func, select

from app.content.pipeline import (
    GenerationFailed,
    RunLog,
    generate_set,
    open_dates,
    run_generation,
    start_run,
)
from app.llm.fake_provider import FakeProvider
from app.models import Card, DailySet, GenerationRun, Source
from tests.conftest import make_set

PUBLISH = date(2026, 12, 25)


@dataclass(frozen=True)
class FakeArticle:
    lang: str
    title: str
    oldid: int
    url: str
    text: str


class FakeWiki:
    def __init__(self) -> None:
        self.fetched: list[str] = []

    async def fetch(self, title: str, lang: str = "en") -> FakeArticle | None:
        self.fetched.append(title)
        text = (
            f"{title} is a remarkable subject. Scientists documented that {title} has exactly "
            f"42 distinctive features recorded in 1901. Other text follows here."
        )
        return FakeArticle(
            lang,
            title,
            1000 + len(self.fetched),
            f"https://en.wikipedia.org/w/index.php?oldid={1000 + len(self.fetched)}",
            text,
        )


def _title(prompt: str) -> str:
    m = re.search(r"Article title: (.+)", prompt)
    assert m
    return m.group(1).strip()


def extract_ok(prompt: str) -> dict:  # type: ignore[type-arg]
    t = _title(prompt)
    return {
        "facts": [
            {
                "claim": f"{t} has 42 distinctive features.",
                "quote_pieces": [
                    f"Scientists documented that {t} has exactly 42 distinctive features"
                ],
                "surprise": 4,
                "category": "doga",
                "forbidden": False,
            }
        ]
    }


def extract_hallucinated(prompt: str) -> dict:  # type: ignore[type-arg]
    t = _title(prompt)
    return {
        "facts": [
            {
                "claim": f"{t} has 99 features.",
                "quote_pieces": [
                    f"Scientists documented that {t} has exactly 99 distinctive features"
                ],
                "surprise": 5,
                "category": "doga",
                "forbidden": False,
            }
        ]
    }


MUTATE = {
    "lie_claim": "It has 24 features.",
    "mutation_type": "number",
    "why_plausible": "Sayı makul görünüyor.",
}
FILLER = "Bu kart yeterince uzun bir bilgi cümlesidir ve oyunun üslup kuralına uyacak biçimde yazılmıştır; uzunluğu tam istenen aralıktadır."


def write_set(prompt: str) -> dict:  # type: ignore[type-arg]
    lie = int(re.search(r"\[(\d)\] LIE", prompt).group(1))  # type: ignore[union-attr]
    cards = [
        {"position": p, "text": (f"(Y{p}) " if p == lie else f"(D{p}) ") + FILLER}
        for p in range(1, 6)
    ]
    return {
        "cards": cards,
        "true_text": "Gerçekte bu konunun tam 42 ayırt edici özelliği vardır; kaynak bunu açıkça belirtir.",
    }


def _lie_pos(prompt: str) -> int:
    return int(re.search(r"\(Y(\d)\)", prompt).group(1))  # type: ignore[union-attr]


def check_ok(prompt: str) -> dict:  # type: ignore[type-arg]
    lie = _lie_pos(prompt)
    return {
        "verdicts": [
            {"position": p, "verdict": "contradicted" if p == lie else "supported", "reason": "-"}
            for p in range(1, 6)
        ]
    }


def check_lie_true(prompt: str) -> dict:  # type: ignore[type-arg]
    return {
        "verdicts": [{"position": p, "verdict": "supported", "reason": "-"} for p in range(1, 6)]
    }


def solve(lie_conf: int):  # type: ignore[no-untyped-def]
    def _s(prompt: str) -> dict:  # type: ignore[type-arg]
        lie = _lie_pos(prompt)
        rest = (100 - lie_conf) // 4
        conf = [lie_conf if p == lie else rest for p in range(1, 6)]
        conf[0 if lie != 1 else 1] += 100 - sum(conf)
        return {"confidences": conf, "reasoning": "-"}

    return _s


def happy_provider() -> FakeProvider:
    return (
        FakeProvider()
        .queue("extract", extract_ok)
        .queue("mutate", MUTATE)
        .queue("write_set", write_set)
        .queue("check", check_ok)
        .queue("solve", solve(30))
    )


async def test_generates_verified_draft_set(session) -> None:  # type: ignore[no-untyped-def]
    provider, wiki, log = happy_provider(), FakeWiki(), RunLog()
    dset = await generate_set(session, provider, wiki, PUBLISH, log=log, rng=random.Random(7))
    assert dset.status == "draft"
    assert dset.difficulty == 0.7
    cards = (
        await session.scalars(select(Card).where(Card.set_id == dset.id).order_by(Card.position))
    ).all()
    assert len(cards) == 5
    lies = [c for c in cards if c.is_lie]
    assert len(lies) == 1 and lies[0].position == dset.lie_position
    assert lies[0].true_text and lies[0].mutation_type == "number" and lies[0].why_plausible
    assert all(c.true_text is None for c in cards if not c.is_lie)
    assert len({c.source_id for c in cards}) == 5
    assert await session.scalar(select(func.count()).select_from(Source)) == 5
    assert log.tokens_in > 0
    # Kör çözücü Haiku rolünde, diğer adımlar üretim rolünde
    roles = {step: role for step, role, _ in provider.calls}
    assert roles["solve"] == "solver" and roles["extract"] == "generation"


async def test_hallucinated_quotes_are_dropped(session) -> None:  # type: ignore[no-untyped-def]
    provider = happy_provider()
    provider._queues["extract"].clear()
    provider.queue("extract", extract_hallucinated)
    log = RunLog()
    with pytest.raises(GenerationFailed):
        await generate_set(session, provider, FakeWiki(), PUBLISH, log=log, rng=random.Random(1))
    assert any("birebir yok" in e["msg"] for e in log.entries)
    assert await session.scalar(select(func.count()).select_from(DailySet)) == 0


async def test_too_easy_set_regenerates_the_lie(session) -> None:  # type: ignore[no-untyped-def]
    provider = happy_provider()
    provider._queues["solve"].clear()
    provider.queue("solve", solve(85), solve(25))
    log = RunLog()
    dset = await generate_set(session, provider, FakeWiki(), PUBLISH, log=log, rng=random.Random(3))
    assert dset.difficulty == 0.75
    assert any("fazla kolay" in e["msg"] for e in log.entries)
    assert sum(1 for s, _, _ in provider.calls if s == "mutate") == 2


async def test_lie_that_is_accidentally_true_is_rejected(session) -> None:  # type: ignore[no-untyped-def]
    provider = happy_provider()
    provider._queues["check"].clear()
    provider.queue("check", check_lie_true, check_ok)
    log = RunLog()
    await generate_set(session, provider, FakeWiki(), PUBLISH, log=log, rng=random.Random(5))
    assert any("çelişmiyor" in e["msg"] for e in log.entries)


async def test_forbidden_facts_are_skipped(session) -> None:  # type: ignore[no-untyped-def]
    def extract_forbidden(prompt: str) -> dict:  # type: ignore[type-arg]
        data = extract_ok(prompt)
        data["facts"][0]["claim"] = "It was used in a famous battle."
        return data

    provider = happy_provider()
    provider._queues["extract"].clear()
    provider.queue("extract", extract_forbidden)
    log = RunLog()
    with pytest.raises(GenerationFailed):
        await generate_set(session, provider, FakeWiki(), PUBLISH, log=log, rng=random.Random(2))
    assert any("yasak" in e["msg"] for e in log.entries)


async def test_run_generation_fills_open_dates_and_records_run(session) -> None:  # type: ignore[no-untyped-def]
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)  # oyun günü 18 -> üretim 19'dan başlar
    await make_set(session, date(2026, 12, 20), number=900)
    assert await open_dates(session, date(2026, 12, 19), 3) == [
        date(2026, 12, 19),
        date(2026, 12, 21),
    ]

    run = await start_run(session, trigger="manual")
    done = await run_generation(
        session, happy_provider(), FakeWiki(), run, 3, now=now, rng=random.Random(9)
    )
    assert done.status == "succeeded"
    assert done.sets_created == 2
    assert done.tokens_in > 0 and done.finished_at is not None
    stored = await session.get(GenerationRun, run.id)
    assert stored is not None and stored.status == "succeeded"
    drafts = (await session.scalars(select(DailySet).where(DailySet.status == "draft"))).all()
    assert sorted(d.publish_date for d in drafts) == [date(2026, 12, 19), date(2026, 12, 21)]
    # Numara tarihten türetilir: 20 Aralık = 900 -> 19 = 899, 21 = 901
    assert {d.publish_date.day: d.number for d in drafts} == {19: 899, 21: 901}
    assert all(d.generation_run_id == run.id for d in drafts)


async def test_rejected_date_is_regenerated(session) -> None:  # type: ignore[no-untyped-def]
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    await make_set(session, date(2026, 12, 18), number=10)
    await make_set(session, date(2026, 12, 19), number=11, status="rejected")
    run = await start_run(session, trigger="manual")
    done = await run_generation(
        session, happy_provider(), FakeWiki(), run, 1, now=now, rng=random.Random(4)
    )
    assert done.status == "succeeded" and done.sets_created == 1
    fresh = await session.scalar(
        select(DailySet).where(
            DailySet.publish_date == date(2026, 12, 19), DailySet.status == "draft"
        )
    )
    assert fresh is not None and fresh.number == 11


def extract_two(prompt: str) -> dict:  # type: ignore[type-arg]
    """Her maddeden iki gerçek: en şaşırtıcısı ilk kullanımda seçilir, ikincisi yedekte kalır."""
    t = _title(prompt)
    data = extract_ok(prompt)
    data["facts"].append(
        {
            "claim": f"{t} is remarkable.",
            "quote_pieces": [f"{t} is a remarkable subject"],
            "surprise": 3,
            "category": "doga",
            "forbidden": False,
        }
    )
    return data


def _provider_with(extract) -> FakeProvider:  # type: ignore[no-untyped-def]
    p = happy_provider()
    p._queues["extract"].clear()
    p.queue("extract", extract)
    return p


async def test_topic_pool_reuses_cooled_articles_without_repeating_facts(  # type: ignore[no-untyped-def]
    session, monkeypatch
) -> None:
    from datetime import timedelta

    from app.content import pipeline

    titles = [f"Konu maddesi {i}" for i in range(6)]
    monkeypatch.setattr(pipeline, "all_topics", lambda: [("doga", t) for t in titles])

    first = await generate_set(
        session,
        _provider_with(extract_two),
        FakeWiki(),
        PUBLISH,
        log=RunLog(),
        rng=random.Random(1),
    )
    first_quotes = set(
        (await session.scalars(select(Card.source_quote).where(Card.set_id == first.id))).all()
    )
    assert all("42 distinctive features" in q for q in first_quotes)

    # Ertesi gün: yalnızca bir taze madde var, diğerleri henüz soğumadı -> üretilemez.
    log = RunLog()
    with pytest.raises(GenerationFailed):
        await generate_set(
            session,
            _provider_with(extract_two),
            FakeWiki(),
            PUBLISH + timedelta(days=1),
            log=log,
            rng=random.Random(2),
        )

    # 30 gün sonra maddeler yeniden kullanılabilir, ama aynı gerçek (alıntı) tekrar seçilmez.
    log = RunLog()
    later = await generate_set(
        session,
        _provider_with(extract_two),
        FakeWiki(),
        PUBLISH + timedelta(days=31),
        log=log,
        rng=random.Random(3),
    )
    later_quotes = set(
        (await session.scalars(select(Card.source_quote).where(Card.set_id == later.id))).all()
    )
    assert later_quotes.isdisjoint(first_quotes)
    assert any("daha önce kullanıldı" in e["msg"] for e in log.entries)


def test_reuse_window_fits_the_topic_pool() -> None:
    """Günde 5 madde tükenir; bekleme süresi havuzun karşılayabileceğinden uzun olamaz."""
    from app.content.pipeline import TOPIC_REUSE_AFTER
    from app.content.topics import all_topics

    assert TOPIC_REUSE_AFTER.days * 5 < len(list(all_topics()))
