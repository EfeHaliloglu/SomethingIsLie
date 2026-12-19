"""Admin uçları: set inceleme/onay, hata bildirimleri, üretim tetikleme ve özet."""

import uuid
from datetime import timedelta
from typing import Annotated, Literal

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.content.pipeline import execute_run, start_run
from app.db import SessionDep
from app.game.calendar import game_date
from app.game.clock import NowDep
from app.models import Card, CardReport, DailySet, GenerationRun, SetStatus
from app.schemas.admin import (
    AdminSetList,
    AdminSetOut,
    AdminSetPatch,
    GenerateOut,
    GenerateRequest,
    OverviewOut,
    ReportOut,
    ReportPatch,
    RunDetailOut,
    RunOut,
)
from app.security.deps import AdminDep, require_admin

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_admin)])

_STALE_RUN = timedelta(hours=2)
_TRANSITIONABLE_STATUSES = frozenset(
    {SetStatus.DRAFT.value, SetStatus.APPROVED.value, SetStatus.REJECTED.value}
)


def _report_out(report: CardReport, card: Card, dset: DailySet) -> ReportOut:
    return ReportOut(
        id=report.id,
        status=report.status,
        reason=report.reason,
        created_at=report.created_at,
        set_date=dset.publish_date,
        set_lang=dset.lang,
        set_number=dset.number,
        card_position=card.position,
        card_text=card.text,
        is_lie=card.is_lie,
    )


@router.get("/sets")
async def list_admin_sets(
    session: SessionDep,
    status_filter: Annotated[SetStatus | None, Query(alias="status")] = None,
    limit: Annotated[int, Query(ge=1, le=200)] = 50,
    offset: Annotated[int, Query(ge=0)] = 0,
    lang: Annotated[Literal["tr", "en"] | None, Query()] = None,
) -> AdminSetList:
    count_stmt = select(func.count()).select_from(DailySet)
    list_stmt = select(DailySet)
    if lang is not None:
        count_stmt = count_stmt.where(DailySet.lang == lang)
        list_stmt = list_stmt.where(DailySet.lang == lang)
    if status_filter is not None:
        count_stmt = count_stmt.where(DailySet.status == status_filter.value)
        list_stmt = list_stmt.where(DailySet.status == status_filter.value)

    total = await session.scalar(count_stmt) or 0
    rows = await session.scalars(
        list_stmt.order_by(DailySet.publish_date.asc(), DailySet.lang.asc())
        .limit(limit)
        .offset(offset)
    )
    return AdminSetList(items=[AdminSetOut.model_validate(row) for row in rows], total=total)


@router.get("/sets/{set_id}")
async def get_admin_set(set_id: uuid.UUID, session: SessionDep) -> AdminSetOut:
    dset = await session.get(DailySet, set_id)
    if dset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Set bulunamadı")
    return AdminSetOut.model_validate(dset)


@router.patch("/sets/{set_id}")
async def patch_admin_set(
    set_id: uuid.UUID,
    body: AdminSetPatch,
    session: SessionDep,
    actor: AdminDep,
    now: NowDep,
) -> AdminSetOut:
    dset = await session.get(DailySet, set_id)
    if dset is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Set bulunamadı")

    if dset.status == SetStatus.REVEALED.value:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Açılmış set düzenlenemez")

    if body.action is not None and dset.status not in _TRANSITIONABLE_STATUSES:
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail="Yayınlanmış veya açılmış setin durumu değiştirilemez",
        )

    card_patches = body.cards or []
    if card_patches:
        if (
            dset.publish_date <= game_date(now) or dset.status == SetStatus.PUBLISHED.value
        ) and any(cp.text is not None for cp in card_patches):
            raise HTTPException(
                status.HTTP_409_CONFLICT,
                detail="Yayın günü gelmiş sette kart metni düzenlenemez",
            )
        cards_by_pos = {card.position: card for card in dset.cards}
        for cp in card_patches:
            card = cards_by_pos.get(cp.position)
            if card is None:
                raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Kart bulunamadı")
            if cp.true_text is not None and not card.is_lie:
                raise HTTPException(
                    status.HTTP_422_UNPROCESSABLE_CONTENT,
                    detail="true_text yalnızca yalan kartında düzenlenebilir",
                )
        for cp in card_patches:
            card = cards_by_pos[cp.position]
            if cp.text is not None:
                card.text = cp.text
            if cp.true_text is not None:
                card.true_text = cp.true_text
            if cp.category is not None:
                card.category = cp.category

    if body.action == "approve":
        dset.status = SetStatus.APPROVED.value
        dset.approved_at = now
        dset.approved_by = actor.user.id if actor.user is not None else None
    elif body.action == "reject":
        dset.status = SetStatus.REJECTED.value

    try:
        await session.commit()
    except IntegrityError:
        await session.rollback()
        raise HTTPException(
            status.HTTP_409_CONFLICT,
            detail="Bu baskıda bu tarih için başka bir etkin set var; önce onu reddedin",
        ) from None
    return AdminSetOut.model_validate(dset)


@router.get("/reports")
async def list_admin_reports(
    session: SessionDep,
    status_filter: Annotated[Literal["open", "accepted", "dismissed"], Query(alias="status")] = (
        "open"
    ),
) -> list[ReportOut]:
    rows = (
        await session.execute(
            select(CardReport, Card, DailySet)
            .join(Card, CardReport.card_id == Card.id)
            .join(DailySet, Card.set_id == DailySet.id)
            .where(CardReport.status == status_filter)
            .order_by(CardReport.created_at.desc())
        )
    ).all()
    return [_report_out(report, card, dset) for report, card, dset in rows]


@router.patch("/reports/{report_id}")
async def patch_admin_report(
    report_id: uuid.UUID,
    body: ReportPatch,
    session: SessionDep,
) -> ReportOut:
    row = (
        await session.execute(
            select(CardReport, Card, DailySet)
            .join(Card, CardReport.card_id == Card.id)
            .join(DailySet, Card.set_id == DailySet.id)
            .where(CardReport.id == report_id)
        )
    ).first()
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Bildirim bulunamadı")

    report, card, dset = row
    report.status = body.status
    if body.status == "accepted" and body.correction_note is not None:
        dset.correction_note = body.correction_note

    await session.commit()
    return _report_out(report, card, dset)


@router.post("/generate", status_code=status.HTTP_202_ACCEPTED)
async def trigger_generation(
    background_tasks: BackgroundTasks,
    session: SessionDep,
    now: NowDep,
    body: GenerateRequest | None = None,
) -> GenerateOut:
    req = body or GenerateRequest()
    # Çift tetiklemeyi engelle; 2 saatten eski "running" kayıt çökmüş sayılır.
    running = await session.scalar(
        select(GenerationRun.id).where(
            GenerationRun.status == "running",
            GenerationRun.started_at > now - _STALE_RUN,
        )
    )
    if running is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Zaten süren bir üretim var")
    run = await start_run(session, trigger="manual", lang=req.lang)
    background_tasks.add_task(execute_run, run.id, req.days)
    return GenerateOut(run_id=run.id)


@router.get("/runs")
async def list_generation_runs(
    session: SessionDep,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[RunOut]:
    rows = await session.scalars(
        select(GenerationRun)
        .order_by(GenerationRun.started_at.desc(), GenerationRun.id.desc())
        .limit(limit)
    )
    return [RunOut.model_validate(row) for row in rows]


@router.get("/runs/{run_id}")
async def get_generation_run(run_id: uuid.UUID, session: SessionDep) -> RunDetailOut:
    run = await session.get(GenerationRun, run_id)
    if run is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Üretim koşusu bulunamadı")
    return RunDetailOut.model_validate(run)


@router.get("/overview")
async def get_admin_overview(session: SessionDep, now: NowDep) -> OverviewOut:
    today = game_date(now)
    approved_ahead = (
        await session.scalar(
            select(func.count())
            .select_from(DailySet)
            .where(DailySet.publish_date > today, DailySet.status == SetStatus.APPROVED.value)
        )
        or 0
    )
    drafts = (
        await session.scalar(
            select(func.count())
            .select_from(DailySet)
            .where(DailySet.status == SetStatus.DRAFT.value)
        )
        or 0
    )
    open_reports = (
        await session.scalar(
            select(func.count()).select_from(CardReport).where(CardReport.status == "open")
        )
        or 0
    )
    last_run_row = await session.scalar(
        select(GenerationRun)
        .order_by(GenerationRun.started_at.desc(), GenerationRun.id.desc())
        .limit(1)
    )
    return OverviewOut(
        approved_ahead=approved_ahead,
        drafts=drafts,
        open_reports=open_reports,
        last_run=RunOut.model_validate(last_run_row) if last_run_row is not None else None,
    )
