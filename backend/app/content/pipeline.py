"""Haftalık içerik üretim hattı.

Bir set için: konu seç → Vikipedi (sabit revizyon) → gerçek çıkar → alıntıyı kodla birebir
doğrula → bir gerçeği bozarak yalan üret → beş kartı baskının dilinde (tr/en) ve aynı
üslupta yaz → her kartı kendi alıntısıyla karşılaştır (doğrular desteklenmeli, yalan
çelişmeli) → kör çözücü (fazla kolaysa yalanı yeniden üret) → taslak set.
Onaylanmayan set yayınlanmaz.
"""

import random
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, date, datetime, timedelta
from typing import Any, Protocol

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.content import prompts
from app.content.topics import all_topics, is_forbidden
from app.content.verify import join_quote, normalize, quote_in_source, split_quote
from app.game.calendar import game_date, utcnow
from app.llm.provider import LLMError, LLMProvider
from app.models import DEFAULT_EDITION, Card, DailySet, GenerationRun, SetStatus, Source

CARD_MIN, CARD_MAX = 120, 190
TRUE_TEXT_MAX = 240
MAX_FACTS_PER_ARTICLE = 6
MIN_SURPRISE = 3
TOO_EASY = 60  # kör çözücü yalana bu kadar ya da fazla güven verirse set fazla kolay
MAX_TOPIC_ATTEMPTS = 14
MAX_LIE_ATTEMPTS = 3
MAX_ARTICLE_CHARS = 120_000
# Konu havuzu sınırlı (~200 madde, set başına 5 -> günde 5 madde): bekleme süresi havuz/5 = 40
# günün altında olmalı, yoksa üretim tıkanır. Aynı gerçeğin tekrar etmemesi için kullanılmış
# alıntılar her zaman elenir; havuz büyüdükçe bu süre uzatılabilir.
TOPIC_REUSE_AFTER = timedelta(days=30)


class ArticleLike(Protocol):
    @property
    def lang(self) -> str: ...
    @property
    def title(self) -> str: ...
    @property
    def oldid(self) -> int: ...
    @property
    def url(self) -> str: ...
    @property
    def text(self) -> str: ...


class WikiLike(Protocol):
    async def fetch(self, title: str, lang: str = "en") -> ArticleLike | None: ...


class GenerationFailed(Exception):
    pass


@dataclass
class Fact:
    claim: str
    quote: str
    category: str
    surprise: int
    article: ArticleLike


@dataclass
class RunLog:
    entries: list[dict[str, Any]] = field(default_factory=list)
    tokens_in: int = 0
    tokens_out: int = 0

    def add(self, step: str, msg: str, **extra: Any) -> None:
        self.entries.append({"t": datetime.now(UTC).isoformat(), "step": step, "msg": msg, **extra})


async def _llm(
    provider: LLMProvider, log: RunLog, step: str, role: str, prompt: str, schema: dict[str, Any]
) -> dict[str, Any]:
    result = await provider.generate_json(
        step=step,
        role="solver" if role == "solver" else "generation",
        system=prompts.load("system"),
        prompt=prompt,
        schema=schema,
    )
    log.tokens_in += result.tokens_in
    log.tokens_out += result.tokens_out
    return result.data


async def _title_last_used(session: AsyncSession, lang: str) -> dict[str, date]:
    """Bu baskıda kart kaynağı olmuş maddeler ve en son kullanıldıkları yayın tarihi."""
    rows = await session.execute(
        select(Source.title, func.max(DailySet.publish_date))
        .join(Card, Card.source_id == Source.id)
        .join(DailySet, DailySet.id == Card.set_id)
        .where(DailySet.lang == lang)
        .group_by(Source.title)
    )
    return {str(title): d for title, d in rows.all()}


async def _used_quote_pieces(session: AsyncSession, lang: str) -> set[str]:
    """Bu baskıda kullanılmış alıntı parçaları (normalize). Aynı gerçek tekrar edilmez."""
    quotes = await session.scalars(
        select(Card.source_quote)
        .join(DailySet, DailySet.id == Card.set_id)
        .where(DailySet.lang == lang)
    )
    return {normalize(piece) for q in quotes.all() for piece in split_quote(q)}


def _repeats_used_fact(pieces: list[str], used: set[str]) -> bool:
    for piece in pieces:
        needle = normalize(piece)
        if any(needle in u or u in needle for u in used):
            return True
    return False


async def extract_facts(
    provider: LLMProvider,
    log: RunLog,
    article: ArticleLike,
    lang: str = DEFAULT_EDITION,
    used_quotes: set[str] | None = None,
) -> list[Fact]:
    """LLM'in önerdiği gerçeklerden yalnızca alıntısı kaynakta birebir geçenleri döner."""
    data = await _llm(
        provider,
        log,
        "extract",
        "generation",
        prompts.render(
            "extract",
            lang,
            max_facts=MAX_FACTS_PER_ARTICLE,
            title=article.title,
            text=article.text[:MAX_ARTICLE_CHARS],
        ),
        prompts.EXTRACT_SCHEMA,
    )
    facts: list[Fact] = []
    for raw in data.get("facts", []):
        pieces = [p for p in raw.get("quote_pieces", []) if isinstance(p, str)]
        claim = str(raw.get("claim", ""))
        if raw.get("forbidden") or is_forbidden(claim):
            log.add("extract", "yasak konu, atlandı", title=article.title)
            continue
        if not pieces or not quote_in_source(pieces, article.text):
            log.add("extract", "alıntı kaynakta birebir yok, atlandı", title=article.title)
            continue
        if used_quotes and _repeats_used_fact(pieces, used_quotes):
            log.add("extract", "bu gerçek daha önce kullanıldı, atlandı", title=article.title)
            continue
        facts.append(
            Fact(
                claim=claim,
                quote=join_quote(pieces),
                category=str(raw.get("category", "")),
                surprise=int(raw.get("surprise", 0)),
                article=article,
            )
        )
    return facts


async def pick_facts(
    session: AsyncSession,
    provider: LLMProvider,
    wiki: WikiLike,
    log: RunLog,
    rng: random.Random,
    *,
    exclude: set[str],
    lang: str = DEFAULT_EDITION,
    as_of: date | None = None,
) -> list[Fact]:
    """Farklı maddelerden ve mümkün olduğunca farklı kategorilerden beş gerçek seçer.

    Önce bu baskıda hiç kullanılmamış maddeler denenir, sonra en az `TOPIC_REUSE_AFTER`
    önce kullanılmış olanlar (ama daha önce kullanılmış bir alıntı yeniden seçilmez).
    """
    last_used = await _title_last_used(session, lang)
    used_quotes = await _used_quote_pieces(session, lang)
    cutoff = (as_of or game_date(utcnow())) - TOPIC_REUSE_AFTER
    fresh = [(c, t) for c, t in all_topics() if t not in last_used and t not in exclude]
    cooled = [
        (c, t)
        for c, t in all_topics()
        if t in last_used and last_used[t] <= cutoff and t not in exclude
    ]
    rng.shuffle(fresh)
    rng.shuffle(cooled)
    pool = fresh + cooled
    # Önce her kategoriden en fazla bir madde; beşe ulaşılamazsa tekrar eden kategoriler.
    distinct: list[tuple[str, str]] = []
    rest: list[tuple[str, str]] = []
    for item in pool:
        (rest if any(item[0] == d[0] for d in distinct) else distinct).append(item)

    chosen: list[Fact] = []
    attempts = 0
    for category, title in distinct + rest:
        if len(chosen) == 5 or attempts >= MAX_TOPIC_ATTEMPTS:
            break
        attempts += 1
        article = await wiki.fetch(title)
        if article is None:
            log.add("wiki", "madde yok ya da anlam ayrımı", title=title)
            continue
        facts = [
            f
            for f in await extract_facts(provider, log, article, lang, used_quotes)
            if f.surprise >= MIN_SURPRISE
        ]
        if not facts:
            log.add("extract", "uygun gerçek yok", title=title)
            continue
        best = max(facts, key=lambda f: f.surprise)
        best.category = best.category or category
        chosen.append(best)
        exclude.add(title)
    if len(chosen) < 5:
        raise GenerationFailed(f"yalnızca {len(chosen)} geçerli gerçek bulunabildi")
    return chosen


def _cards_block(facts: list[Fact], lie_pos: int, lie_claim: str) -> str:
    lines = []
    for pos, f in enumerate(facts, start=1):
        kind = "LIE" if pos == lie_pos else "TRUE"
        claim = lie_claim if pos == lie_pos else f.claim
        lines.append(f"[{pos}] {kind}\nclaim: {claim}\nsource quote: {f.quote}")
    return "\n\n".join(lines)


def _check_block(texts: dict[int, str], facts: list[Fact]) -> str:
    return "\n\n".join(
        f"[{pos}] card: {texts[pos]}\nsource quote: {facts[pos - 1].quote}" for pos in range(1, 6)
    )


def _normalize_confidences(raw: list[Any]) -> list[int]:
    vals = [max(0, int(v)) for v in raw[:5]] + [0] * max(0, 5 - len(raw))
    total = sum(vals) or 1
    scaled = [round(v * 100 / total) for v in vals]
    scaled[scaled.index(max(scaled))] += 100 - sum(scaled)
    return scaled


@dataclass
class DraftSet:
    facts: list[Fact]
    lie_position: int
    texts: dict[int, str]
    true_text: str
    mutation_type: str
    why_plausible: str
    difficulty: float


async def build_draft(
    provider: LLMProvider,
    log: RunLog,
    facts: list[Fact],
    rng: random.Random,
    lang: str = DEFAULT_EDITION,
) -> DraftSet:
    lie_pos = rng.randint(1, 5)
    target = facts[lie_pos - 1]
    for attempt in range(1, MAX_LIE_ATTEMPTS + 1):
        mut = await _llm(
            provider,
            log,
            "mutate",
            "generation",
            prompts.render("mutate", lang, claim=target.claim, quote=target.quote),
            prompts.MUTATE_SCHEMA,
        )
        lie_claim = str(mut["lie_claim"])
        if is_forbidden(lie_claim):
            log.add("mutate", "yalan yasak konuya kaydı", attempt=attempt)
            continue
        written = await _llm(
            provider,
            log,
            "write_set",
            "generation",
            prompts.render("write_set", lang, cards=_cards_block(facts, lie_pos, lie_claim)),
            prompts.WRITE_SET_SCHEMA,
        )
        texts = {int(c["position"]): str(c["text"]).strip() for c in written["cards"]}
        true_text = str(written["true_text"]).strip()
        if sorted(texts) != [1, 2, 3, 4, 5]:
            log.add("write_set", "beş kart dönmedi", attempt=attempt)
            continue
        bad_len = [p for p, t in texts.items() if not CARD_MIN <= len(t) <= CARD_MAX]
        if bad_len or not true_text or len(true_text) > TRUE_TEXT_MAX:
            log.add("write_set", "uzunluk kuralı tutmadı", positions=bad_len, attempt=attempt)
            continue
        if any(is_forbidden(t) for t in texts.values()):
            log.add("write_set", "kart metni yasak konuya kaydı", attempt=attempt)
            continue

        check = await _llm(
            provider,
            log,
            "check",
            "generation",
            prompts.render("check", lang, cards=_check_block(texts, facts)),
            prompts.CHECK_SCHEMA,
        )
        verdicts = {int(v["position"]): v["verdict"] for v in check["verdicts"]}
        unsupported = [p for p in range(1, 6) if p != lie_pos and verdicts.get(p) != "supported"]
        if unsupported:
            log.add("check", "doğru kart alıntıyla desteklenmiyor", positions=unsupported)
            continue
        if verdicts.get(lie_pos) != "contradicted":
            log.add("check", "yalan alıntıyla çelişmiyor (yanlışlıkla doğru olabilir)")
            continue

        solve = await _llm(
            provider,
            log,
            "solve",
            "solver",
            prompts.render(
                "solve", lang, cards="\n".join(f"[{p}] {texts[p]}" for p in range(1, 6))
            ),
            prompts.SOLVE_SCHEMA,
        )
        conf = _normalize_confidences(list(solve["confidences"]))
        lie_conf = conf[lie_pos - 1]
        if lie_conf >= TOO_EASY:
            log.add("solve", "fazla kolay, yalan yeniden üretilecek", lie_confidence=lie_conf)
            continue
        log.add("solve", "kör çözücü geçti", lie_confidence=lie_conf)
        return DraftSet(
            facts=facts,
            lie_position=lie_pos,
            texts=texts,
            true_text=true_text,
            mutation_type=str(mut["mutation_type"]),
            why_plausible=str(mut["why_plausible"]),
            difficulty=round(1 - lie_conf / 100, 2),
        )
    raise GenerationFailed("yalan kalite kontrollerinden geçemedi")


async def _source_row(session: AsyncSession, a: ArticleLike) -> Source:
    row = await session.scalar(
        select(Source).where(
            Source.lang == a.lang, Source.title == a.title, Source.oldid == a.oldid
        )
    )
    if row is None:
        row = Source(lang=a.lang, title=a.title, url=a.url, oldid=a.oldid)
        session.add(row)
        await session.flush()
    return row


async def number_for_date(session: AsyncSession, d: date, lang: str = DEFAULT_EDITION) -> int:
    """Set numarası yayın tarihinden türetilir: oyuncu "Dosya No."yu tarih sırasıyla görür."""
    anchor = (
        await session.execute(
            select(DailySet.number, DailySet.publish_date)
            .where(DailySet.lang == lang, DailySet.status != SetStatus.REJECTED.value)
            .order_by(DailySet.publish_date.asc())
            .limit(1)
        )
    ).first()
    if anchor is None:
        return 1
    return int(anchor.number + (d - anchor.publish_date).days)


async def save_draft(
    session: AsyncSession,
    draft: DraftSet,
    publish_date: date,
    run_id: uuid.UUID | None,
    lang: str = DEFAULT_EDITION,
) -> DailySet:
    number = await number_for_date(session, publish_date, lang)
    dset = DailySet(
        lang=lang,
        number=number,
        publish_date=publish_date,
        status=SetStatus.DRAFT.value,
        lie_position=draft.lie_position,
        difficulty=draft.difficulty,
        generation_run_id=run_id,
    )
    for pos, fact in enumerate(draft.facts, start=1):
        src = await _source_row(session, fact.article)
        is_lie = pos == draft.lie_position
        dset.cards.append(
            Card(
                position=pos,
                text=draft.texts[pos],
                is_lie=is_lie,
                true_text=draft.true_text if is_lie else None,
                source_id=src.id,
                source_quote=fact.quote,
                mutation_type=draft.mutation_type if is_lie else None,
                why_plausible=draft.why_plausible if is_lie else None,
                category=fact.category,
            )
        )
    session.add(dset)
    await session.commit()
    return dset


async def generate_set(
    session: AsyncSession,
    provider: LLMProvider,
    wiki: WikiLike,
    publish_date: date,
    *,
    log: RunLog,
    rng: random.Random,
    run_id: uuid.UUID | None = None,
    lang: str = DEFAULT_EDITION,
) -> DailySet:
    exclude: set[str] = set()
    facts = await pick_facts(
        session, provider, wiki, log, rng, exclude=exclude, lang=lang, as_of=publish_date
    )
    draft = await build_draft(provider, log, facts, rng, lang)
    dset = await save_draft(session, draft, publish_date, run_id, lang)
    log.add(
        "save",
        "taslak set kaydedildi",
        lang=lang,
        date=publish_date.isoformat(),
        number=dset.number,
    )
    return dset


async def open_dates(
    session: AsyncSession, start: date, days: int, lang: str = DEFAULT_EDITION
) -> list[date]:
    """Önümüzdeki günlerden bu baskıda reddedilmemiş seti olmayanlar."""
    wanted = [start + timedelta(days=i) for i in range(days)]
    taken = set(
        (
            await session.scalars(
                select(DailySet.publish_date).where(
                    DailySet.lang == lang,
                    DailySet.publish_date.in_(wanted),
                    DailySet.status != SetStatus.REJECTED.value,
                )
            )
        ).all()
    )
    return [d for d in wanted if d not in taken]


async def run_generation(
    session: AsyncSession,
    provider: LLMProvider,
    wiki: WikiLike,
    run: GenerationRun,
    days: int,
    *,
    now: datetime | None = None,
    rng: random.Random | None = None,
) -> GenerationRun:
    log = RunLog()
    rng = rng or random.Random()  # noqa: S311 — kriptografik değil, konu/konum seçimi
    start = game_date(now or utcnow()) + timedelta(days=1)
    lang = run.lang or DEFAULT_EDITION
    dates = await open_dates(session, start, days, lang)
    created = failed = 0
    for d in dates:
        try:
            await generate_set(
                session, provider, wiki, d, log=log, rng=rng, run_id=run.id, lang=lang
            )
            created += 1
        except (GenerationFailed, LLMError) as exc:
            await session.rollback()
            failed += 1
            log.add("error", str(exc), date=d.isoformat())
    run = await session.get(GenerationRun, run.id) or run
    run.sets_created = created
    run.status = "succeeded" if failed == 0 else ("partial" if created else "failed")
    if not dates:
        log.add("info", "üretilecek boş tarih yok")
    run.log = log.entries
    run.tokens_in = log.tokens_in
    run.tokens_out = log.tokens_out
    run.finished_at = datetime.now(UTC)
    await session.commit()
    return run


async def start_run(
    session: AsyncSession, *, trigger: str, lang: str = DEFAULT_EDITION
) -> GenerationRun:
    """`running` durumunda bir GenerationRun satırı açar ve commit eder."""
    run = GenerationRun(status="running", trigger=trigger, lang=lang, log=[])
    session.add(run)
    await session.commit()
    await session.refresh(run)
    return run


ProviderFactory = Callable[[], LLMProvider]


async def execute_run(run_id: uuid.UUID, days: int) -> None:
    """Kendi oturumunu açar; önümüzdeki `days` günün boş tarihleri için taslak set üretir."""
    from app.config import get_settings
    from app.content.wiki import WikiClient
    from app.db import get_sessionmaker
    from app.llm.anthropic_provider import AnthropicProvider

    settings = get_settings()
    wiki = WikiClient()
    try:
        async with get_sessionmaker()() as session:
            run = await session.get(GenerationRun, run_id)
            if run is None:
                return
            if not settings.anthropic_api_key:
                run.status = "failed"
                run.log = [{"step": "config", "msg": "ANTHROPIC_API_KEY tanımlı değil"}]
                run.finished_at = datetime.now(UTC)
                await session.commit()
                return
            await run_generation(session, AnthropicProvider(settings), wiki, run, days)
    finally:
        await wiki.aclose()
