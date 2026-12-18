"""Opak token'lar: refresh token rotation + tekrar kullanım tespiti, misafir token'ları.

Refresh token'lar yüksek entropili rastgele değerlerdir; sunucuda yalnızca SHA-256 hash'leri durur.
"""

import hashlib
import secrets
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import RefreshToken, User
from app.models.base import new_id


class RefreshError(Exception):
    """Refresh token geçersiz, süresi dolmuş ya da iptal edilmiş."""


class RefreshReuseDetected(RefreshError):
    """Daha önce kullanılmış bir token tekrar geldi: aile iptal edildi."""


def new_opaque_token() -> str:
    return secrets.token_urlsafe(32)


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class IssuedRefresh:
    token: str
    family_id: uuid.UUID
    expires_at: datetime


async def issue_refresh_token(
    session: AsyncSession,
    user_id: uuid.UUID,
    days: int,
    *,
    family_id: uuid.UUID | None = None,
    user_agent: str | None = None,
) -> IssuedRefresh:
    raw = new_opaque_token()
    fam = family_id or new_id()
    expires = datetime.now(UTC) + timedelta(days=days)
    session.add(
        RefreshToken(
            user_id=user_id,
            family_id=fam,
            token_hash=sha256_hex(raw),
            expires_at=expires,
            user_agent=(user_agent or "")[:300] or None,
        )
    )
    await session.flush()
    return IssuedRefresh(token=raw, family_id=fam, expires_at=expires)


async def revoke_family(session: AsyncSession, family_id: uuid.UUID) -> None:
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )


async def revoke_all_for_user(session: AsyncSession, user_id: uuid.UUID) -> None:
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=datetime.now(UTC))
    )


async def find_family(session: AsyncSession, raw: str) -> uuid.UUID | None:
    row = await session.scalar(
        select(RefreshToken.family_id).where(RefreshToken.token_hash == sha256_hex(raw))
    )
    return row


async def rotate_refresh_token(
    session: AsyncSession, raw: str, days: int, *, user_agent: str | None = None
) -> tuple[User, IssuedRefresh]:
    """Token'ı tüketir ve aynı ailede yenisini verir. Çağıran commit eder.

    Tekrar kullanımda aile iptal edilir, değişiklik commit'lenir ve RefreshReuseDetected atılır.
    """
    tok = await session.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == sha256_hex(raw)).with_for_update()
    )
    if tok is None:
        raise RefreshError("bilinmeyen token")
    now = datetime.now(UTC)
    if tok.revoked_at is not None:
        raise RefreshError("iptal edilmiş token")
    if tok.used_at is not None:
        await revoke_family(session, tok.family_id)
        await session.commit()
        raise RefreshReuseDetected("token tekrar kullanıldı")
    if tok.expires_at <= now:
        raise RefreshError("süresi dolmuş token")
    user = await session.get(User, tok.user_id)
    if user is None:
        raise RefreshError("kullanıcı yok")
    tok.used_at = now
    issued = await issue_refresh_token(
        session, user.id, days, family_id=tok.family_id, user_agent=user_agent
    )
    return user, issued
