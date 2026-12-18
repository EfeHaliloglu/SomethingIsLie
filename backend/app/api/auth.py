"""Kayıt, giriş, token yenileme ve çıkış."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Cookie, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from app import ratelimit
from app.config import Settings
from app.db import SessionDep
from app.models import User
from app.ratelimit import limiter
from app.schemas.auth import Credentials, LoginRequest, TokenResponse, UserOut
from app.security.cookies import REFRESH_COOKIE, clear_refresh_cookie, set_refresh_cookie
from app.security.deps import CurrentUserDep, OptionalGuestDep, SettingsDep
from app.security.jwt import create_access_token
from app.security.passwords import hash_password, needs_rehash, verify_password
from app.security.tokens import (
    RefreshError,
    find_family,
    issue_refresh_token,
    revoke_all_for_user,
    revoke_family,
    rotate_refresh_token,
)

router = APIRouter(prefix="/auth", tags=["auth"])

RefreshCookie = Annotated[str | None, Cookie(alias=REFRESH_COOKIE)]
BAD_CREDENTIALS = "Kullanıcı adı veya parola hatalı"


async def _start_session(
    session: SessionDep, settings: Settings, user: User, request: Request, response: Response
) -> TokenResponse:
    issued = await issue_refresh_token(
        session,
        user.id,
        settings.refresh_token_days,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    set_refresh_cookie(response, issued.token, issued.expires_at)
    token, expires_in = create_access_token(settings, user.id, user.role)
    return TokenResponse(
        access_token=token, expires_in=expires_in, user=UserOut.model_validate(user)
    )


@router.post("/register", status_code=status.HTTP_201_CREATED)
@limiter.limit(ratelimit.REGISTER)
async def register(
    request: Request,
    response: Response,
    body: Credentials,
    session: SessionDep,
    settings: SettingsDep,
    guest: OptionalGuestDep,
) -> TokenResponse:
    exists = await session.scalar(select(User.id).where(User.username == body.username))
    if exists is not None:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Bu kullanıcı adı alınmış")
    user = User(username=body.username, password_hash=await hash_password(body.password))
    user.last_login_at = datetime.now(UTC)
    session.add(user)
    try:
        await session.flush()
    except IntegrityError as exc:
        await session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Bu kullanıcı adı alınmış") from exc
    if guest is not None:
        guest.merged_into_user_id = user.id
        from app.game.merge import merge_guest_history

        await merge_guest_history(session, guest.id, user.id)
    await session.refresh(user)
    return await _start_session(session, settings, user, request, response)


@router.post("/login")
@limiter.limit(ratelimit.LOGIN)
async def login(
    request: Request,
    response: Response,
    body: LoginRequest,
    session: SessionDep,
    settings: SettingsDep,
) -> TokenResponse:
    user = await session.scalar(select(User).where(User.username == body.username))
    ok = await verify_password(user.password_hash if user else None, body.password)
    if user is None or not ok:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail=BAD_CREDENTIALS)
    if needs_rehash(user.password_hash):
        user.password_hash = await hash_password(body.password)
    user.last_login_at = datetime.now(UTC)
    return await _start_session(session, settings, user, request, response)


@router.post("/refresh")
@limiter.limit(ratelimit.REFRESH)
async def refresh(
    request: Request,
    response: Response,
    session: SessionDep,
    settings: SettingsDep,
    gy_refresh: RefreshCookie = None,
) -> TokenResponse:
    if not gy_refresh:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Oturum bulunamadı")
    try:
        user, issued = await rotate_refresh_token(
            session,
            gy_refresh,
            settings.refresh_token_days,
            user_agent=request.headers.get("user-agent"),
        )
    except RefreshError as exc:
        await session.rollback()
        # Hata yanıtında da çerezi temizle (FastAPI HTTPException yanıta header taşır).
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Oturumun süresi doldu, yeniden giriş yap",
            headers={"Set-Cookie": _expired_refresh_cookie_header()},
        ) from exc
    await session.commit()
    set_refresh_cookie(response, issued.token, issued.expires_at)
    token, expires_in = create_access_token(settings, user.id, user.role)
    return TokenResponse(
        access_token=token, expires_in=expires_in, user=UserOut.model_validate(user)
    )


def _expired_refresh_cookie_header() -> str:
    probe = Response()
    clear_refresh_cookie(probe)
    return probe.headers["set-cookie"]


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(
    response: Response,
    session: SessionDep,
    user: CurrentUserDep,
    gy_refresh: RefreshCookie = None,
) -> None:
    if gy_refresh:
        family = await find_family(session, gy_refresh)
        if family is not None:
            await revoke_family(session, family)
            await session.commit()
    clear_refresh_cookie(response)


@router.post("/logout-all", status_code=status.HTTP_204_NO_CONTENT)
async def logout_all(response: Response, session: SessionDep, user: CurrentUserDep) -> None:
    await revoke_all_for_user(session, user.id)
    await session.commit()
    clear_refresh_cookie(response)
