"""Misafir kimliği: HttpOnly çerez, sunucuda yalnızca hash, kayıtta hesaba taşınma."""

import uuid

from sqlalchemy import select

from app.models import Guest
from app.security.cookies import GUEST_COOKIE
from tests.conftest import PASSWORD


async def test_create_guest_sets_httponly_cookie_and_stores_hash(client, session) -> None:  # type: ignore[no-untyped-def]
    r = await client.post("/api/v1/guests")
    assert r.status_code == 201
    gid = uuid.UUID(r.json()["guest_id"])
    cookie = r.headers["set-cookie"]
    assert cookie.startswith(f"{GUEST_COOKIE}=")
    low = cookie.lower()
    assert "httponly" in low and "secure" in low and "path=/api" in low

    raw = cookie.split(";", 1)[0].split("=", 1)[1]
    guest = await session.get(Guest, gid)
    assert guest is not None
    assert guest.token_hash != raw and len(guest.token_hash) == 64


async def test_existing_guest_cookie_is_reused(client) -> None:  # type: ignore[no-untyped-def]
    first = (await client.post("/api/v1/guests")).json()["guest_id"]
    second = await client.post("/api/v1/guests")
    assert second.status_code == 200
    assert second.json()["guest_id"] == first


async def test_register_merges_guest_into_user(client, session) -> None:  # type: ignore[no-untyped-def]
    gid = uuid.UUID((await client.post("/api/v1/guests")).json()["guest_id"])
    r = await client.post("/api/v1/auth/register", json={"username": "ayse", "password": PASSWORD})
    assert r.status_code == 201
    guest = await session.scalar(select(Guest).where(Guest.id == gid))
    assert guest is not None
    await session.refresh(guest)
    assert str(guest.merged_into_user_id) == r.json()["user"]["id"]


async def test_merged_guest_cookie_no_longer_identifies(client) -> None:  # type: ignore[no-untyped-def]
    first = (await client.post("/api/v1/guests")).json()["guest_id"]
    await client.post("/api/v1/auth/register", json={"username": "ayse", "password": PASSWORD})
    r = await client.post("/api/v1/guests")
    assert r.status_code == 201
    assert r.json()["guest_id"] != first
