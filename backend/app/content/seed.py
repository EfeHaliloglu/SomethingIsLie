"""Başlangıç setlerini (seed/sets.json) veritabanına yükler. Var olan tarihleri atlar.

Her set isteğe bağlı `lang` alanı taşıyabilir (tr/en, varsayılan tr); numara ve tarih
çakışması baskı içinde denetlenir.
"""

import json
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import DEFAULT_EDITION, EDITIONS, Card, DailySet, MutationType, SetStatus, Source

SEED_FILE = Path(__file__).resolve().parents[2] / "seed" / "sets.json"
CATEGORIES = frozenset({"doga", "uzay", "bilim", "cografya", "tarih", "icat", "dil", "sanat"})


def load_seed_file(path: Path = SEED_FILE) -> list[dict[str, Any]]:
    data = json.loads(path.read_text(encoding="utf-8"))
    sets: list[dict[str, Any]] = data["sets"]
    for i, s in enumerate(sets, 1):
        validate_set(s, label=f"set {i}")
    return sets


def validate_set(s: dict[str, Any], *, label: str = "set") -> None:
    if s.get("lang", DEFAULT_EDITION) not in EDITIONS:
        raise ValueError(f"{label}: bilinmeyen baskı {s.get('lang')!r}")
    cards = s["cards"]
    if [c["position"] for c in cards] != [1, 2, 3, 4, 5]:
        raise ValueError(f"{label}: kart konumları 1-5 olmalı")
    lies = [c for c in cards if c["is_lie"]]
    if len(lies) != 1 or lies[0]["position"] != s["lie_position"]:
        raise ValueError(f"{label}: tam bir yalan olmalı ve lie_position ile uyuşmalı")
    lie = lies[0]
    if not lie.get("true_text") or lie.get("mutation_type") not in set(MutationType):
        raise ValueError(f"{label}: yalan kartında true_text ve geçerli mutation_type olmalı")
    for c in cards:
        if c["category"] not in CATEGORIES:
            raise ValueError(f"{label}: bilinmeyen kategori {c['category']!r}")
        if not c.get("source_quote") or not c["source"].get("oldid"):
            raise ValueError(f"{label}: her kartın alıntısı ve sabitlenmiş kaynağı olmalı")


async def _source(session: AsyncSession, src: dict[str, Any]) -> Source:
    row = await session.scalar(
        select(Source).where(
            Source.lang == src["lang"], Source.title == src["title"], Source.oldid == src["oldid"]
        )
    )
    if row is None:
        row = Source(lang=src["lang"], title=src["title"], url=src["url"], oldid=src["oldid"])
        session.add(row)
        await session.flush()
    return row


async def load_seed(session: AsyncSession, sets: list[dict[str, Any]], start: date) -> list[date]:
    """Setleri start'tan itibaren ardışık günlere onaylı olarak yazar. Eklenen tarihleri döner."""
    added: list[date] = []
    next_number: dict[str, int] = {}
    offsets: dict[str, int] = {}
    for s in sets:
        lang = s.get("lang", DEFAULT_EDITION)
        offset = offsets.get(lang, 0)
        offsets[lang] = offset + 1
        d = start + timedelta(days=offset)
        if lang not in next_number:
            top = await session.scalar(
                select(func.max(DailySet.number)).where(DailySet.lang == lang)
            )
            next_number[lang] = (top or 0) + 1
        taken = await session.scalar(
            select(DailySet.id).where(DailySet.lang == lang, DailySet.publish_date == d)
        )
        if taken:
            continue
        dset = DailySet(
            lang=lang,
            number=next_number[lang],
            publish_date=d,
            status=SetStatus.APPROVED.value,
            lie_position=s["lie_position"],
            approved_at=datetime.now(UTC),
        )
        for c in s["cards"]:
            src = await _source(session, c["source"])
            dset.cards.append(
                Card(
                    position=c["position"],
                    text=c["text"],
                    is_lie=c["is_lie"],
                    true_text=c.get("true_text"),
                    source_id=src.id,
                    source_quote=c["source_quote"],
                    mutation_type=c.get("mutation_type"),
                    why_plausible=c.get("why_plausible"),
                    category=c["category"],
                )
            )
        session.add(dset)
        await session.flush()
        next_number[lang] += 1
        added.append(d)
    await session.commit()
    return added
