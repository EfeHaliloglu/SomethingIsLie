"""Paylaşım: cevapsız Open Graph görseli ve önizleme sayfası.

`/share/{tarih}/{gönderim}` sosyal ağların önizleme kartını okuduğu küçük bir HTML döner ve oyuncuyu
uygulamaya yönlendirir. Görselde ve sayfada kart metni ya da yalanın yeri yoktur.
"""

import html
import uuid
from datetime import date

import anyio
from fastapi import APIRouter, HTTPException, Response, status
from fastapi.responses import HTMLResponse
from sqlalchemy import select

from app.db import SessionDep
from app.game.calendar import is_revealed
from app.game.calibration import calibration_grade
from app.game.clock import NowDep
from app.game.queries import get_visible_set
from app.game.reveal import ensure_revealed
from app.models import DEFAULT_EDITION, DailySet, Submission, UserStats
from app.security.deps import SettingsDep
from app.share.og import ShareCard, render_cached

router = APIRouter(prefix="/share", tags=["share"])
_NOT_FOUND = "Paylaşım bulunamadı"


async def _share_card(
    session: SessionDep, d: date, submission_id: uuid.UUID, now: NowDep
) -> ShareCard:
    # Gönderim kimliği seti (ve baskısını) belirler; tarih yalnızca tutarlılık için denetlenir.
    sub = await session.get(Submission, submission_id)
    if sub is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=_NOT_FOUND)
    lang = await session.scalar(select(DailySet.lang).where(DailySet.id == sub.set_id))
    dset = await get_visible_set(session, d, now, lang or DEFAULT_EDITION)
    if dset is None or dset.id != sub.set_id:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail=_NOT_FOUND)
    revealed = is_revealed(dset.publish_date, now)
    if revealed and sub.score is None:
        await ensure_revealed(session, dset, now)
        await session.refresh(sub)
    grade = None
    if revealed and sub.user_id is not None:
        stats = await session.get(UserStats, sub.user_id)
        if stats is not None:
            grade = calibration_grade(stats.calibration, stats.games_scored)
    return ShareCard(
        number=dset.number,
        day=dset.publish_date,
        score=sub.score if revealed else None,
        grade=grade,
        lang=dset.lang,
    )


_PAGE_TEXT = {
    "tr": {
        "site": "Günün Yalanı",
        "points": "{s} puan",
        "grade": " · kalibrasyon {g}",
        "pitch": "Beş ifade, biri yalan. Sen bulabilir misin?",
    },
    "en": {
        "site": "Lie of the Day",
        "points": "{s} points",
        "grade": " · calibration {g}",
        "pitch": "Five statements, one lie. Can you spot it?",
    },
}


def _cache_header(card: ShareCard) -> str:
    # Açılıştan önce kart değişecek (puan gelecek); sonrasında neredeyse sabit.
    return "public, max-age=86400" if card.score is not None else "public, max-age=300"


@router.get("/{d}/{submission_id}.png", response_class=Response)
async def share_image(
    d: date, submission_id: uuid.UUID, session: SessionDep, now: NowDep
) -> Response:
    card = await _share_card(session, d, submission_id, now)
    png = await anyio.to_thread.run_sync(render_cached, card)
    return Response(
        content=png,
        media_type="image/png",
        headers={"Cache-Control": _cache_header(card), "X-Content-Type-Options": "nosniff"},
    )


@router.get("/{d}/{submission_id}", response_class=HTMLResponse)
async def share_page(
    d: date, submission_id: uuid.UUID, session: SessionDep, now: NowDep, settings: SettingsDep
) -> HTMLResponse:
    card = await _share_card(session, d, submission_id, now)
    origin = settings.public_origin.rstrip("/")
    image = f"{origin}/api/v1/share/{d.isoformat()}/{submission_id}.png"
    query = "" if card.lang == DEFAULT_EDITION else f"?lang={card.lang}"
    target = (
        f"{origin}/dosya/{d.isoformat()}{query}" if card.score is not None else f"{origin}/{query}"
    )
    t = _PAGE_TEXT.get(card.lang, _PAGE_TEXT[DEFAULT_EDITION])
    title = f"{t['site']} #{card.number}"
    if card.score is not None:
        desc = t["points"].format(s=f"{card.score:.0f}")
        desc += t["grade"].format(g=card.grade) if card.grade else ""
        desc += " — " + t["pitch"]
    else:
        desc = t["pitch"]
    e = html.escape
    page = f"""<!doctype html>
<html lang="{e(card.lang)}"><head><meta charset="utf-8">
<title>{e(title)}</title>
<meta name="robots" content="noindex">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{e(t["site"])}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:image" content="{e(image)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta http-equiv="refresh" content="0; url={e(target)}">
</head><body><p><a href="{e(target)}">{e(title)}</a></p></body></html>"""
    return HTMLResponse(
        page,
        headers={
            "Cache-Control": _cache_header(card),
            "Content-Security-Policy": "default-src 'none'; img-src 'self'",
        },
    )
