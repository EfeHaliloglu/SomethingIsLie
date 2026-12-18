"""Argon2id parola hash'leme. Hash işlemleri event loop'u bloklamasın diye thread'de çalışır."""

from anyio import to_thread
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

_hasher = PasswordHasher()  # argon2id, RFC 9106 düşük bellek profili (t=3, m=64 MiB, p=4)

# Kullanıcı bulunamadığında da aynı süreyi harcamak için sabit bir hash.
_DUMMY_HASH = _hasher.hash("gy-dummy-password-for-timing")


def hash_password_sync(password: str) -> str:
    return _hasher.hash(password)


def verify_password_sync(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False


def needs_rehash(password_hash: str) -> bool:
    return _hasher.check_needs_rehash(password_hash)


async def hash_password(password: str) -> str:
    return await to_thread.run_sync(hash_password_sync, password)


async def verify_password(password_hash: str | None, password: str) -> bool:
    """Hash yoksa (kullanıcı bulunamadı) sahte bir doğrulama yapıp False döner."""
    if password_hash is None:
        await to_thread.run_sync(verify_password_sync, _DUMMY_HASH, password)
        return False
    return await to_thread.run_sync(verify_password_sync, password_hash, password)
