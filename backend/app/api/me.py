"""/me kullanıcı ve kişisel API anahtarı uç noktaları."""

import uuid
from datetime import UTC, datetime

from anyio import to_thread
from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import select

from app.db import SessionDep
from app.game.calendar import game_date
from app.game.calibration import calibration_error, calibration_grade
from app.game.clock import NowDep
from app.game.stats import compute_streak
from app.models import ApiKey, DailySet, Role, Submission, UserStats
from app.schemas.auth import (
    ApiKeyCreate,
    ApiKeyCreated,
    ApiKeyOut,
    DeleteMeRequest,
    MeUpdate,
    UserOut,
)
from app.schemas.sets import HistoryItem, MeStatsOut
from app.security import api_keys
from app.security.api_keys import ALL_SCOPES, SCOPE_ADMIN, SCOPE_READ_PUBLIC, generate_key
from app.security.cookies import clear_refresh_cookie
from app.security.deps import CurrentUserDep
from app.security.passwords import verify_password

router = APIRouter(tags=["me"])


@router.get("/me", response_model=UserOut)
async def get_me(user: CurrentUserDep) -> UserOut:
    return UserOut.model_validate(user)


@router.get("/me/stats", response_model=MeStatsOut)
async def get_me_stats(user: CurrentUserDep, session: SessionDep, now: NowDep) -> MeStatsOut:
    stats = await session.get(UserStats, user.id)
    sub_rows = (
        await session.execute(
            select(DailySet.lang, DailySet.publish_date, DailySet.number, Submission.score)
            .join(DailySet, DailySet.id == Submission.set_id)
            .where(Submission.user_id == user.id)
            .order_by(DailySet.publish_date.asc())
        )
    ).all()
    current_streak, best_streak = compute_streak(
        (row.publish_date for row in sub_rows), game_date(now)
    )
    history = [
        HistoryItem(lang=row.lang, date=row.publish_date, number=row.number, score=row.score)
        for row in sub_rows
        if row.score is not None
    ]
    if stats is None:
        return MeStatsOut(
            current_streak=current_streak,
            best_streak=best_streak,
            history=history,
        )
    return MeStatsOut(
        games_scored=stats.games_scored,
        avg_score=stats.avg_score,
        best_score=stats.best_score,
        lies_caught=stats.lies_caught,
        calibration=stats.calibration,
        mutations=stats.mutations,
        current_streak=current_streak,
        best_streak=best_streak,
        calibration_error=calibration_error(stats.calibration),
        calibration_grade=calibration_grade(stats.calibration, stats.games_scored),
        history=history,
    )


@router.patch("/me", response_model=UserOut)
async def update_me(body: MeUpdate, user: CurrentUserDep, session: SessionDep) -> UserOut:
    updates = body.model_dump(exclude_none=True)
    for field, value in updates.items():
        setattr(user, field, value)
    if updates:
        await session.commit()
    return UserOut.model_validate(user)


@router.delete("/me", status_code=status.HTTP_204_NO_CONTENT)
async def delete_me(body: DeleteMeRequest, user: CurrentUserDep, session: SessionDep) -> Response:
    if not await verify_password(user.password_hash, body.password):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Parola hatalı")
    key_ids = list(await session.scalars(select(ApiKey.id).where(ApiKey.user_id == user.id)))
    await session.delete(user)
    await session.commit()
    for key_id in key_ids:
        api_keys.cache.drop_key_id(key_id)
    response = Response(status_code=status.HTTP_204_NO_CONTENT)
    clear_refresh_cookie(response)
    return response


@router.get("/me/api-keys", response_model=list[ApiKeyOut])
async def list_api_keys(user: CurrentUserDep, session: SessionDep) -> list[ApiKeyOut]:
    rows = await session.scalars(
        select(ApiKey).where(ApiKey.user_id == user.id).order_by(ApiKey.created_at.asc())
    )
    return [ApiKeyOut.model_validate(row) for row in rows]


@router.post("/me/api-keys", response_model=ApiKeyCreated, status_code=status.HTTP_201_CREATED)
async def create_api_key(
    body: ApiKeyCreate, user: CurrentUserDep, session: SessionDep
) -> ApiKeyCreated:
    scopes = list(dict.fromkeys(body.scopes)) or [SCOPE_READ_PUBLIC]
    invalid_scopes = [scope for scope in scopes if scope not in ALL_SCOPES]
    if invalid_scopes:
        raise HTTPException(
            status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Geçersiz kapsam: {', '.join(invalid_scopes)}",
        )
    if SCOPE_ADMIN in scopes and user.role != Role.ADMIN.value:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            detail="Yönetici kapsamı yalnızca yöneticiler içindir",
        )

    generated = await to_thread.run_sync(generate_key)
    row = ApiKey(
        user_id=user.id,
        name=body.name,
        prefix=generated.prefix,
        key_hash=generated.key_hash,
        scopes=scopes,
    )
    session.add(row)
    await session.commit()
    await session.refresh(row)
    return ApiKeyCreated(
        id=row.id,
        name=row.name,
        prefix=row.prefix,
        scopes=row.scopes,
        created_at=row.created_at,
        last_used_at=row.last_used_at,
        revoked_at=row.revoked_at,
        key=generated.full_key,
    )


@router.delete("/me/api-keys/{key_id}", status_code=status.HTTP_204_NO_CONTENT)
async def revoke_api_key(key_id: uuid.UUID, user: CurrentUserDep, session: SessionDep) -> Response:
    row = await session.scalar(select(ApiKey).where(ApiKey.id == key_id, ApiKey.user_id == user.id))
    if row is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="API anahtarı bulunamadı")
    row.revoked_at = datetime.now(UTC)
    await session.commit()
    api_keys.cache.drop_key_id(key_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
