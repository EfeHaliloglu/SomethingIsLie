"""API anahtarları: `gy_live_<8 hex önek>_<43 karakter sır>`.

Önek veritabanında düz metin ve indeksli; sır yalnızca argon2id hash'i olarak saklanır.
Doğrulanmış anahtarlar 5 dakika süreç belleğinde önbelleklenir (argon2 her istekte pahalı).
İptal aynı süreçte önbelleği hemen temizler; diğer worker'larda en geç 5 dakika sürer.
"""

import hashlib
import secrets
import time
import uuid
from dataclasses import dataclass
from datetime import UTC, datetime

from anyio import to_thread
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.models import ApiKey
from app.security.passwords import hash_password_sync, verify_password_sync

KEY_PREFIX = "gy_live_"
PREFIX_LEN = 8
SECRET_LEN = 43
KEY_LEN = len(KEY_PREFIX) + PREFIX_LEN + 1 + SECRET_LEN
CACHE_TTL_SECONDS = 300

SCOPE_READ_PUBLIC = "read:public"
SCOPE_ADMIN = "admin"
ALL_SCOPES = frozenset({SCOPE_READ_PUBLIC, SCOPE_ADMIN})


@dataclass(frozen=True)
class GeneratedKey:
    full_key: str
    prefix: str
    key_hash: str


@dataclass(frozen=True)
class ApiPrincipal:
    key_id: uuid.UUID | None  # None: .env'deki önyükleme admin anahtarı
    user_id: uuid.UUID | None
    scopes: frozenset[str]

    def has(self, scope: str) -> bool:
        return scope in self.scopes or SCOPE_ADMIN in self.scopes


def generate_key() -> GeneratedKey:
    prefix = secrets.token_hex(PREFIX_LEN // 2)
    secret = secrets.token_urlsafe(32)
    assert len(secret) == SECRET_LEN
    full = f"{KEY_PREFIX}{prefix}_{secret}"
    return GeneratedKey(full_key=full, prefix=prefix, key_hash=hash_password_sync(secret))


def parse_key(full_key: str) -> tuple[str, str] | None:
    """(önek, sır) döner; biçim yanlışsa None. Sır '_' içerebildiği için konumla ayrıştırılır."""
    if len(full_key) != KEY_LEN or not full_key.startswith(KEY_PREFIX):
        return None
    prefix = full_key[len(KEY_PREFIX) : len(KEY_PREFIX) + PREFIX_LEN]
    sep = full_key[len(KEY_PREFIX) + PREFIX_LEN]
    secret = full_key[len(KEY_PREFIX) + PREFIX_LEN + 1 :]
    if sep != "_" or any(c not in "0123456789abcdef" for c in prefix):
        return None
    return prefix, secret


class _Cache:
    def __init__(self) -> None:
        self._items: dict[str, tuple[float, ApiPrincipal]] = {}

    @staticmethod
    def _k(full_key: str) -> str:
        return hashlib.sha256(full_key.encode()).hexdigest()

    def get(self, full_key: str) -> ApiPrincipal | None:
        hit = self._items.get(self._k(full_key))
        if hit is None:
            return None
        expires, principal = hit
        if expires < time.monotonic():
            self._items.pop(self._k(full_key), None)
            return None
        return principal

    def put(self, full_key: str, principal: ApiPrincipal) -> None:
        self._items[self._k(full_key)] = (time.monotonic() + CACHE_TTL_SECONDS, principal)

    def drop_key_id(self, key_id: uuid.UUID) -> None:
        for k, (_, p) in list(self._items.items()):
            if p.key_id == key_id:
                self._items.pop(k, None)

    def clear(self) -> None:
        self._items.clear()


cache = _Cache()


async def authenticate_api_key(
    session: AsyncSession, settings: Settings, full_key: str
) -> ApiPrincipal | None:
    cached = cache.get(full_key)
    if cached is not None:
        return cached
    parsed = parse_key(full_key)
    if parsed is None:
        return None
    prefix, secret = parsed

    row = await session.scalar(
        select(ApiKey).where(ApiKey.prefix == prefix, ApiKey.revoked_at.is_(None))
    )
    if row is not None:
        if not await to_thread.run_sync(verify_password_sync, row.key_hash, secret):
            return None
        principal = ApiPrincipal(key_id=row.id, user_id=row.user_id, scopes=frozenset(row.scopes))
        await session.execute(
            update(ApiKey).where(ApiKey.id == row.id).values(last_used_at=datetime.now(UTC))
        )
        await session.commit()
        cache.put(full_key, principal)
        return principal

    if settings.admin_api_key_hash:
        ok = await to_thread.run_sync(verify_password_sync, settings.admin_api_key_hash, full_key)
        if ok:
            principal = ApiPrincipal(key_id=None, user_id=None, scopes=frozenset({SCOPE_ADMIN}))
            cache.put(full_key, principal)
            return principal
    return None
