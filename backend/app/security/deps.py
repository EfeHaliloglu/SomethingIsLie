"""FastAPI bağımlılıkları: oturum açmış kullanıcı, misafir, API anahtarı, admin."""

import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Cookie, Depends, Header, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select

from app.config import Settings, get_settings
from app.db import SessionDep
from app.models import Guest, Role, User
from app.security.api_keys import (
    SCOPE_ADMIN,
    SCOPE_READ_PUBLIC,
    ApiPrincipal,
    authenticate_api_key,
)
from app.security.cookies import GUEST_COOKIE
from app.security.jwt import InvalidToken, decode_access_token
from app.security.tokens import sha256_hex

SettingsDep = Annotated[Settings, Depends(get_settings)]

_bearer = HTTPBearer(auto_error=False)
BearerDep = Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)]


def _unauthorized(detail: str = "Oturum gerekli") -> HTTPException:
    return HTTPException(
        status.HTTP_401_UNAUTHORIZED, detail=detail, headers={"WWW-Authenticate": "Bearer"}
    )


async def get_optional_user(
    session: SessionDep, settings: SettingsDep, creds: BearerDep
) -> User | None:
    if creds is None:
        return None
    try:
        claims = decode_access_token(settings, creds.credentials)
    except InvalidToken as exc:
        raise _unauthorized("Geçersiz ya da süresi dolmuş oturum") from exc
    user = await session.get(User, claims.sub)
    if user is None:
        raise _unauthorized("Geçersiz ya da süresi dolmuş oturum")
    return user


OptionalUserDep = Annotated[User | None, Depends(get_optional_user)]


async def get_current_user(user: OptionalUserDep) -> User:
    if user is None:
        raise _unauthorized()
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def get_optional_guest(
    session: SessionDep,
    gy_guest: Annotated[str | None, Cookie(alias=GUEST_COOKIE)] = None,
) -> Guest | None:
    if not gy_guest:
        return None
    guest = await session.scalar(select(Guest).where(Guest.token_hash == sha256_hex(gy_guest)))
    if guest is None or guest.merged_into_user_id is not None:
        return None
    return guest


OptionalGuestDep = Annotated[Guest | None, Depends(get_optional_guest)]


@dataclass(frozen=True)
class Player:
    """Oyunu oynayan kimlik: kayıtlı kullanıcı ya da misafir (biri dolu)."""

    user: User | None
    guest: Guest | None

    @property
    def user_id(self) -> uuid.UUID | None:
        return self.user.id if self.user else None

    @property
    def guest_id(self) -> uuid.UUID | None:
        return self.guest.id if self.guest else None


async def get_optional_player(user: OptionalUserDep, guest: OptionalGuestDep) -> Player | None:
    if user is not None:
        return Player(user=user, guest=None)
    if guest is not None:
        return Player(user=None, guest=guest)
    return None


OptionalPlayerDep = Annotated[Player | None, Depends(get_optional_player)]


async def get_player(player: OptionalPlayerDep) -> Player:
    if player is None:
        raise _unauthorized("Oturum ya da misafir kimliği gerekli")
    return player


PlayerDep = Annotated[Player, Depends(get_player)]


async def get_optional_api_principal(
    session: SessionDep,
    settings: SettingsDep,
    x_api_key: Annotated[str | None, Header(alias="X-API-Key")] = None,
) -> ApiPrincipal | None:
    if not x_api_key:
        return None
    principal = await authenticate_api_key(session, settings, x_api_key)
    if principal is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Geçersiz API anahtarı")
    return principal


ApiPrincipalDep = Annotated[ApiPrincipal | None, Depends(get_optional_api_principal)]


async def require_read_public(principal: ApiPrincipalDep) -> ApiPrincipal:
    if principal is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="API anahtarı gerekli")
    if not principal.has(SCOPE_READ_PUBLIC):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Yetki kapsamı yetersiz")
    return principal


@dataclass(frozen=True)
class AdminActor:
    user: User | None
    api_key: ApiPrincipal | None


async def require_admin(user: OptionalUserDep, principal: ApiPrincipalDep) -> AdminActor:
    if principal is not None:
        if SCOPE_ADMIN in principal.scopes:
            return AdminActor(user=None, api_key=principal)
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Yetki kapsamı yetersiz")
    if user is None:
        raise _unauthorized()
    if user.role != Role.ADMIN.value:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Yönetici yetkisi gerekli")
    return AdminActor(user=user, api_key=None)


AdminDep = Annotated[AdminActor, Depends(require_admin)]
