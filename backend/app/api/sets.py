"""Set uçları: bugün, mühürleme, geçmiş set, arşiv ve hata bildirimi."""

import uuid
from datetime import date as dt_date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, Request, status
from sqlalchemy import ColumnElement, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import ratelimit
from app.db import SessionDep
from app.game.calendar import game_date, is_revealed, reveal_at
from app.game.clock import NowDep
from app.game.editions import EditionQuery
from app.game.queries import get_visible_set
from app.game.reveal import ensure_revealed
from app.models import PLAYABLE_STATUSES, CardReport, DailySet, SetStats, Submission
from app.ratelimit import limiter
from app.schemas.sets import (
    ArchiveSetItem,
    ArchiveSetList,
    CardReportCreate,
    CardReportOut,
    RevealedCardOut,
    RevealedSetOut,
    RevealedSubmissionOut,
    SetStatsOut,
    SubmissionCreate,
    SubmissionOut,
    UnrevealedCardOut,
    UnrevealedSetOut,
)
from app.security.deps import OptionalPlayerDep, Player, PlayerDep

router = APIRouter(tags=["sets"])


def _submission_owner_cond(player: Player) -> ColumnElement[bool]:
    if player.user_id is not None:
        return Submission.user_id == player.user_id
    return Submission.guest_id == player.guest_id


async def _get_submission(
    session: AsyncSession, set_id: uuid.UUID, player: Player | None
) -> Submission | None:
    if player is None:
        return None
    return await session.scalar(
        select(Submission).where(Submission.set_id == set_id, _submission_owner_cond(player))
    )


def _unrevealed_response(dset: DailySet, sub: Submission | None) -> UnrevealedSetOut:
    return UnrevealedSetOut(
        lang=dset.lang,
        number=dset.number,
        date=dset.publish_date,
        revealed=False,
        reveal_at=reveal_at(dset.publish_date),
        cards=[UnrevealedCardOut.model_validate(c) for c in dset.cards],
        submission=SubmissionOut.model_validate(sub) if sub is not None else None,
    )


@router.get("/sets/today")
async def get_today_set(
    session: SessionDep, player: OptionalPlayerDep, now: NowDep, lang: EditionQuery = "tr"
) -> UnrevealedSetOut:
    dset = await get_visible_set(session, game_date(now), now, lang)
    if dset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Bugün için dosya yok")
    sub = await _get_submission(session, dset.id, player)
    return _unrevealed_response(dset, sub)


@router.post("/sets/today/submission", status_code=status.HTTP_201_CREATED)
@limiter.limit(ratelimit.SUBMISSION)
async def create_today_submission(
    request: Request,
    body: SubmissionCreate,
    session: SessionDep,
    player: PlayerDep,
    now: NowDep,
    lang: EditionQuery = "tr",
) -> SubmissionOut:
    dset = await get_visible_set(session, game_date(now), now, lang)
    if dset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Bugün için dosya yok")

    existing = await _get_submission(session, dset.id, player)
    if existing is not None:
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="Bu dosya için zaten gönderim yaptınız"
        )

    dwell_ms = (
        None if (player.user is not None and not player.user.polygraph_opt_in) else body.dwell_ms
    )
    sub = Submission(
        set_id=dset.id,
        user_id=player.user_id,
        guest_id=player.guest_id,
        confidences=body.confidences,
        dwell_ms=dwell_ms,
        submitted_at=now,
    )
    session.add(sub)
    try:
        await session.commit()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT, detail="Bu dosya için zaten gönderim yaptınız"
        ) from exc
    await session.refresh(sub)
    return SubmissionOut.model_validate(sub)


@router.get("/sets")
async def list_sets(
    session: SessionDep,
    player: OptionalPlayerDep,
    now: NowDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 30,
    offset: Annotated[int, Query(ge=0)] = 0,
    lang: EditionQuery = "tr",
) -> ArchiveSetList:
    visible = (
        DailySet.lang == lang,
        DailySet.status.in_(PLAYABLE_STATUSES),
        DailySet.publish_date <= game_date(now),
    )
    total = await session.scalar(select(func.count()).select_from(DailySet).where(*visible)) or 0
    rows = (
        await session.execute(
            select(DailySet.id, DailySet.number, DailySet.publish_date)
            .where(*visible)
            .order_by(DailySet.publish_date.desc())
            .limit(limit)
            .offset(offset)
        )
    ).all()

    subs_by_set: dict[uuid.UUID, Submission] = {}
    if player is not None and rows:
        set_ids = [row.id for row in rows]
        subs = await session.scalars(
            select(Submission).where(Submission.set_id.in_(set_ids), _submission_owner_cond(player))
        )
        subs_by_set = {s.set_id: s for s in subs}

    items: list[ArchiveSetItem] = []
    for set_id, number, publish_date in rows:
        revealed = is_revealed(publish_date, now)
        sub = subs_by_set.get(set_id)
        items.append(
            ArchiveSetItem(
                number=number,
                date=publish_date,
                revealed=revealed,
                played=sub is not None,
                score=sub.score if (revealed and sub is not None) else None,
            )
        )
    return ArchiveSetList(items=items, total=total)


@router.get("/sets/{d}")
async def get_set_by_date(
    d: dt_date,
    session: SessionDep,
    player: OptionalPlayerDep,
    now: NowDep,
    lang: EditionQuery = "tr",
) -> UnrevealedSetOut | RevealedSetOut:
    dset = await get_visible_set(session, d, now, lang)
    if dset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Dosya bulunamadı")

    if not is_revealed(d, now):
        sub = await _get_submission(session, dset.id, player)
        return _unrevealed_response(dset, sub)

    await ensure_revealed(session, dset, now)
    stats = await session.get(SetStats, dset.id)
    sub = await _get_submission(session, dset.id, player)
    return RevealedSetOut(
        lang=dset.lang,
        number=dset.number,
        date=dset.publish_date,
        revealed=True,
        lie_position=dset.lie_position,
        cards=[RevealedCardOut.model_validate(c) for c in dset.cards],
        correction_note=dset.correction_note,
        stats=SetStatsOut.model_validate(stats) if stats is not None else None,
        submission=RevealedSubmissionOut.model_validate(sub) if sub is not None else None,
    )


@router.post("/sets/{d}/cards/{position}/report", status_code=status.HTTP_201_CREATED)
@limiter.limit(ratelimit.REPORT)
async def report_card(
    request: Request,
    d: dt_date,
    position: Annotated[int, Path(ge=1, le=5)],
    body: CardReportCreate,
    session: SessionDep,
    player: PlayerDep,
    now: NowDep,
    lang: EditionQuery = "tr",
) -> CardReportOut:
    dset = await get_visible_set(session, d, now, lang)
    if dset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Dosya bulunamadı")

    card = next((c for c in dset.cards if c.position == position), None)
    if card is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Kart bulunamadı")

    report = CardReport(
        card_id=card.id,
        user_id=player.user_id,
        guest_id=player.guest_id,
        reason=body.reason,
        status="open",
    )
    session.add(report)
    await session.commit()
    await session.refresh(report)
    return CardReportOut(id=report.id, status=report.status)
