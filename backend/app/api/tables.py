"""Masa: arkadaşlarla davet koduyla kurulan özel haftalık sıralama.

Sıralama yalnızca açılmış setlerin puanlarından hesaplanır; açılmamış setin puanı zaten
yoktur (`submissions.score` açılışta yazılır), bu yüzden masa hiçbir cevabı sızdıramaz.
Kod, üye olmayan için "yok" (404) gibi davranır: masanın varlığı da sızmaz.
"""

import secrets
import uuid
from datetime import date, timedelta
from typing import Annotated

from fastapi import APIRouter, HTTPException, Query, Request, Response, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app import ratelimit
from app.db import SessionDep
from app.game.calendar import game_date, is_revealed
from app.game.clock import NowDep
from app.game.reveal import ensure_revealed
from app.models import (
    PLAYABLE_STATUSES,
    DailySet,
    FriendTable,
    FriendTableMember,
    Submission,
    User,
)
from app.ratelimit import limiter
from app.schemas.tables import TableCreate, TableDetail, TableMemberRow, TableOut
from app.security.deps import CurrentUserDep

router = APIRouter(tags=["tables"])

CODE_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"  # 0/O, 1/I/L karışmasın
CODE_LENGTH = 8
MAX_MEMBERS = 50
MAX_TABLES_PER_USER = 20


def _new_code() -> str:
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(CODE_LENGTH))


def _normalize(code: str) -> str:
    return code.strip().upper().replace("-", "")


def _not_found() -> HTTPException:
    return HTTPException(status.HTTP_404_NOT_FOUND, detail="Masa bulunamadı")


async def _member_count(session: AsyncSession, table_id: uuid.UUID) -> int:
    n = await session.scalar(
        select(func.count())
        .select_from(FriendTableMember)
        .where(FriendTableMember.table_id == table_id)
    )
    return int(n or 0)


async def _tables_of(session: AsyncSession, user_id: uuid.UUID) -> int:
    n = await session.scalar(
        select(func.count())
        .select_from(FriendTableMember)
        .where(FriendTableMember.user_id == user_id)
    )
    return int(n or 0)


async def _settle_owner(session: AsyncSession, table: FriendTable) -> bool:
    """Sahip yoksa ya da artık üye değilse en eski üyeye devreder; üye kalmadıysa masayı siler.

    Masa hâlâ varsa True döner. Değişiklik olursa commit eder.
    """
    members = list(
        await session.scalars(
            select(FriendTableMember.user_id)
            .where(FriendTableMember.table_id == table.id)
            .order_by(FriendTableMember.joined_at, FriendTableMember.user_id)
        )
    )
    if not members:
        await session.delete(table)
        await session.commit()
        return False
    if table.owner_id not in members:
        table.owner_id = members[0]
        await session.commit()
    return True


async def _table_for_member(session: AsyncSession, code: str, user: User) -> FriendTable:
    table = await session.scalar(
        select(FriendTable)
        .join(FriendTableMember, FriendTableMember.table_id == FriendTable.id)
        .where(FriendTable.code == _normalize(code), FriendTableMember.user_id == user.id)
    )
    if table is None or not await _settle_owner(session, table):
        raise _not_found()
    return table


def _out(table: FriendTable, user: User, member_count: int) -> TableOut:
    return TableOut(
        code=table.code,
        name=table.name,
        member_count=member_count,
        is_owner=table.owner_id == user.id,
    )


@router.post("/tables", status_code=status.HTTP_201_CREATED)
@limiter.limit(ratelimit.TABLE_CREATE)
async def create_table(
    request: Request, body: TableCreate, session: SessionDep, user: CurrentUserDep
) -> TableOut:
    if await _tables_of(session, user.id) >= MAX_TABLES_PER_USER:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="En fazla masa sayısına ulaştın")
    for _ in range(5):
        table = FriendTable(code=_new_code(), name=body.name, owner_id=user.id)
        session.add(table)
        try:
            await session.flush()
        except IntegrityError:
            await session.rollback()
            continue
        session.add(FriendTableMember(table_id=table.id, user_id=user.id))
        await session.commit()
        return _out(table, user, 1)
    raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, detail="Kod üretilemedi, tekrar dene")


@router.get("/tables")
async def list_tables(session: SessionDep, user: CurrentUserDep) -> list[TableOut]:
    counts = (
        select(FriendTableMember.table_id, func.count().label("n"))
        .group_by(FriendTableMember.table_id)
        .subquery()
    )
    rows = await session.execute(
        select(FriendTable, counts.c.n)
        .join(FriendTableMember, FriendTableMember.table_id == FriendTable.id)
        .join(counts, counts.c.table_id == FriendTable.id)
        .where(FriendTableMember.user_id == user.id)
        .order_by(FriendTableMember.joined_at)
    )
    return [_out(t, user, int(n)) for t, n in rows.all()]


@router.post("/tables/{code}/join")
@limiter.limit(ratelimit.TABLE_JOIN)
async def join_table(
    request: Request, code: str, session: SessionDep, user: CurrentUserDep
) -> TableOut:
    table = await session.scalar(
        select(FriendTable).where(FriendTable.code == _normalize(code)).with_for_update()
    )
    if table is None:
        raise _not_found()
    already = await session.get(FriendTableMember, (table.id, user.id))
    if already is None:
        count = await _member_count(session, table.id)
        if count == 0:
            # Son üyesi hesabını silmiş, sahipsiz kalmış masa: yok say.
            await session.delete(table)
            await session.commit()
            raise _not_found()
        if count >= MAX_MEMBERS:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="Masa dolu")
        if await _tables_of(session, user.id) >= MAX_TABLES_PER_USER:
            raise HTTPException(status.HTTP_409_CONFLICT, detail="En fazla masa sayısına ulaştın")
        session.add(FriendTableMember(table_id=table.id, user_id=user.id))
        await session.commit()
    else:
        await session.commit()  # FOR UPDATE kilidini bırak
    await _settle_owner(session, table)
    return _out(table, user, await _member_count(session, table.id))


def _week_bounds(d: date) -> tuple[date, date]:
    start = d - timedelta(days=d.weekday())
    return start, start + timedelta(days=6)


@router.get("/tables/{code}")
async def get_table(
    code: str,
    session: SessionDep,
    user: CurrentUserDep,
    now: NowDep,
    week: Annotated[date | None, Query(description="Haftanın herhangi bir günü")] = None,
) -> TableDetail:
    table = await _table_for_member(session, code, user)
    # Varsayılan: son açılan setin haftası (Pazartesi sabahı geçen haftanın sonucu görünür).
    start, end = _week_bounds(week or game_date(now) - timedelta(days=1))

    week_sets = list(
        await session.scalars(
            select(DailySet).where(
                DailySet.publish_date.between(start, end),
                DailySet.status.in_(PLAYABLE_STATUSES),
            )
        )
    )
    for dset in week_sets:
        if dset.revealed_at is None and is_revealed(dset.publish_date, now):
            await ensure_revealed(session, dset, now)
    revealed_ids = [s.id for s in week_sets if s.revealed_at is not None]

    # Aynı günü iki baskıda (tr/en) oynayan çift puan almasın: gün başına en iyi puan sayılır.
    best_per_day = (
        select(
            Submission.user_id.label("user_id"),
            DailySet.publish_date.label("day"),
            func.max(Submission.score).label("best"),
        )
        .join(DailySet, DailySet.id == Submission.set_id)
        .where(Submission.set_id.in_(revealed_ids), Submission.score.is_not(None))
        .group_by(Submission.user_id, DailySet.publish_date)
        .subquery()
    )
    totals = (
        select(
            best_per_day.c.user_id,
            func.sum(best_per_day.c.best).label("total"),
            func.count().label("games"),
        )
        .group_by(best_per_day.c.user_id)
        .subquery()
    )
    rows = (
        await session.execute(
            select(
                User.id,
                User.username,
                func.coalesce(totals.c.total, 0.0),
                func.coalesce(totals.c.games, 0),
            )
            .join(FriendTableMember, FriendTableMember.user_id == User.id)
            .outerjoin(totals, totals.c.user_id == User.id)
            .where(FriendTableMember.table_id == table.id)
        )
    ).all()
    ordered = sorted(rows, key=lambda r: (-float(r[2]), str(r[1]).casefold()))

    members: list[TableMemberRow] = []
    rank = 0
    previous: float | None = None
    for i, (uid, username, total, games) in enumerate(ordered, start=1):
        score = round(float(total), 2)
        if score != previous:
            rank, previous = i, score
        members.append(
            TableMemberRow(
                username=str(username),
                total_score=score,
                games=int(games),
                rank=rank,
                is_me=uid == user.id,
                is_owner=uid == table.owner_id,
            )
        )

    return TableDetail(
        code=table.code,
        name=table.name,
        member_count=len(members),
        is_owner=table.owner_id == user.id,
        week_start=start,
        week_end=end,
        revealed_sets=len(revealed_ids),
        members=members,
    )


@router.delete("/tables/{code}/members/me", status_code=status.HTTP_204_NO_CONTENT)
async def leave_table(code: str, session: SessionDep, user: CurrentUserDep) -> Response:
    table = await _table_for_member(session, code, user)
    membership = await session.get(FriendTableMember, (table.id, user.id))
    if membership is not None:
        await session.delete(membership)
        await session.commit()
    await _settle_owner(session, table)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete("/tables/{code}/members/{username}", status_code=status.HTTP_204_NO_CONTENT)
async def remove_member(
    code: str, username: str, session: SessionDep, user: CurrentUserDep
) -> Response:
    table = await _table_for_member(session, code, user)
    if table.owner_id != user.id:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Yalnızca masa sahibi çıkarabilir")
    target = await session.scalar(select(User).where(User.username == username))
    if target is not None and target.id == user.id:
        raise HTTPException(
            status.HTTP_400_BAD_REQUEST, detail="Kendini çıkarmak için masadan ayrıl"
        )
    membership = await session.get(FriendTableMember, (table.id, target.id)) if target else None
    if membership is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Bu kullanıcı masada değil")
    await session.delete(membership)
    await session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
