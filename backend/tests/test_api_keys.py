"""Kişisel API anahtarları ve .env önyükleme admin anahtarı."""

import re

from sqlalchemy import select, update

from app.config import get_settings
from app.models import ApiKey, User
from app.security.passwords import hash_password_sync
from tests.conftest import bearer, register

KEY_RE = re.compile(r"^gy_live_[0-9a-f]{8}_[A-Za-z0-9_-]{43}$")


async def _create(client, token: str, **body: object):  # type: ignore[no-untyped-def]
    payload = {"name": "telegram"} | body
    return await client.post("/api/v1/me/api-keys", json=payload, headers=bearer(token))


async def test_create_key_shows_secret_once_and_stores_only_hash(client, session) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    r = await _create(client, token)
    assert r.status_code == 201
    body = r.json()
    assert KEY_RE.match(body["key"])
    assert body["scopes"] == ["read:public"]
    assert body["prefix"] == body["key"][8:16]

    row = await session.scalar(select(ApiKey))
    assert row is not None
    secret = body["key"][17:]
    assert row.key_hash.startswith("$argon2id$")
    assert secret not in row.key_hash and body["key"] not in row.key_hash

    listed = (await client.get("/api/v1/me/api-keys", headers=bearer(token))).json()
    assert len(listed) == 1
    assert "key" not in listed[0] and "key_hash" not in listed[0]
    assert listed[0]["prefix"] == body["prefix"]


async def test_key_authenticates_and_bad_keys_fail(client) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    key = (await _create(client, token)).json()["key"]

    ok = await client.get("/api/v1/keys/whoami", headers={"X-API-Key": key})
    assert ok.status_code == 200
    assert ok.json()["scopes"] == ["read:public"]

    wrong_secret = key[:-4] + ("aaaa" if not key.endswith("aaaa") else "bbbb")
    for bad in (wrong_secret, "gy_live_short", "x" * len(key)):
        assert (
            await client.get("/api/v1/keys/whoami", headers={"X-API-Key": bad})
        ).status_code == 401
    assert (await client.get("/api/v1/keys/whoami")).status_code == 401


async def test_last_used_at_is_recorded(client, session) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    key = (await _create(client, token)).json()["key"]
    await client.get("/api/v1/keys/whoami", headers={"X-API-Key": key})
    row = await session.scalar(select(ApiKey))
    assert row is not None
    await session.refresh(row)
    assert row.last_used_at is not None


async def test_revoked_key_stops_working_immediately(client) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    created = (await _create(client, token)).json()
    key = created["key"]
    assert (await client.get("/api/v1/keys/whoami", headers={"X-API-Key": key})).status_code == 200

    r = await client.delete(f"/api/v1/me/api-keys/{created['id']}", headers=bearer(token))
    assert r.status_code == 204
    assert (await client.get("/api/v1/keys/whoami", headers={"X-API-Key": key})).status_code == 401
    listed = (await client.get("/api/v1/me/api-keys", headers=bearer(token))).json()
    assert listed[0]["revoked_at"] is not None


async def test_cannot_revoke_someone_elses_key(make_client) -> None:  # type: ignore[no-untyped-def]
    a = await make_client()
    b = await make_client()
    ta = (await register(a, "ayse"))["access_token"]
    tb = (await register(b, "mehmet"))["access_token"]
    kid = (await _create(a, ta)).json()["id"]
    r = await b.delete(f"/api/v1/me/api-keys/{kid}", headers=bearer(tb))
    assert r.status_code == 404


async def test_admin_scope_only_for_admin_users(client, session) -> None:  # type: ignore[no-untyped-def]
    data = await register(client, "ayse")
    token = data["access_token"]
    assert (await _create(client, token, scopes=["admin"])).status_code == 403
    assert (await _create(client, token, scopes=["delete:everything"])).status_code == 422

    await session.execute(update(User).values(role="admin"))
    await session.commit()
    r = await _create(client, token, scopes=["admin"])
    assert r.status_code == 201
    assert r.json()["scopes"] == ["admin"]


async def test_bootstrap_admin_key_from_env_hash(client) -> None:  # type: ignore[no-untyped-def]
    from app.security.api_keys import generate_key

    full = generate_key().full_key
    s = get_settings()
    s.admin_api_key_hash = hash_password_sync(full)
    try:
        r = await client.get("/api/v1/keys/whoami", headers={"X-API-Key": full})
        assert r.status_code == 200
        assert r.json()["scopes"] == ["admin"]
    finally:
        s.admin_api_key_hash = None
