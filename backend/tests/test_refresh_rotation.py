"""Refresh token rotation, tekrar kullanım tespiti, çıkış."""

from datetime import UTC, datetime, timedelta

from sqlalchemy import select, update

from app.models import RefreshToken
from app.security.cookies import REFRESH_COOKIE
from tests.conftest import PASSWORD, bearer, register


def _refresh_cookie(client) -> str:  # type: ignore[no-untyped-def]
    for c in client.cookies.jar:
        if c.name == REFRESH_COOKIE:
            return c.value  # type: ignore[no-any-return]
    raise AssertionError("refresh çerezi yok")


async def _refresh_with(client, raw: str):  # type: ignore[no-untyped-def]
    client.cookies.clear()
    client.cookies.set(REFRESH_COOKIE, raw, domain="testserver.local", path="/api/v1/auth")
    return await client.post("/api/v1/auth/refresh")


async def test_refresh_rotates_token_and_returns_new_access(client, session) -> None:  # type: ignore[no-untyped-def]
    await register(client, "ayse")
    first = _refresh_cookie(client)
    r = await client.post("/api/v1/auth/refresh")
    assert r.status_code == 200
    assert r.json()["access_token"]
    second = _refresh_cookie(client)
    assert second != first

    rows = (await session.scalars(select(RefreshToken))).all()
    assert len(rows) == 2
    assert len({row.family_id for row in rows}) == 1
    assert all(len(row.token_hash) == 64 and row.token_hash != first for row in rows)


async def test_new_refresh_token_gets_fresh_seven_days(client, session) -> None:  # type: ignore[no-untyped-def]
    await register(client, "ayse")
    await client.post("/api/v1/auth/refresh")
    newest = (
        await session.scalars(select(RefreshToken).order_by(RefreshToken.created_at.desc()))
    ).first()
    assert newest is not None
    remaining = newest.expires_at - datetime.now(UTC)
    assert timedelta(days=6, hours=23) < remaining <= timedelta(days=7)


async def test_reuse_of_old_token_revokes_whole_family(client) -> None:  # type: ignore[no-untyped-def]
    await register(client, "ayse")
    stolen = _refresh_cookie(client)
    assert (await client.post("/api/v1/auth/refresh")).status_code == 200
    legit_new = _refresh_cookie(client)

    replay = await _refresh_with(client, stolen)
    assert replay.status_code == 401

    after = await _refresh_with(client, legit_new)
    assert after.status_code == 401


async def test_missing_unknown_and_expired_refresh_rejected(client, session) -> None:  # type: ignore[no-untyped-def]
    client.cookies.clear()
    assert (await client.post("/api/v1/auth/refresh")).status_code == 401
    assert (await _refresh_with(client, "bilinmeyen-token")).status_code == 401

    await register(client, "ayse")
    raw = _refresh_cookie(client)
    await session.execute(
        update(RefreshToken).values(expires_at=datetime.now(UTC) - timedelta(seconds=1))
    )
    await session.commit()
    assert (await _refresh_with(client, raw)).status_code == 401


async def test_logout_revokes_current_family_only(make_client) -> None:  # type: ignore[no-untyped-def]
    phone = await make_client()
    laptop = await make_client()
    token = (await register(phone, "ayse"))["access_token"]
    await laptop.post("/api/v1/auth/login", json={"username": "ayse", "password": PASSWORD})

    r = await phone.post("/api/v1/auth/logout", headers=bearer(token))
    assert r.status_code == 204
    assert (await phone.post("/api/v1/auth/refresh")).status_code == 401
    assert (await laptop.post("/api/v1/auth/refresh")).status_code == 200


async def test_logout_all_revokes_every_session(make_client) -> None:  # type: ignore[no-untyped-def]
    phone = await make_client()
    laptop = await make_client()
    token = (await register(phone, "ayse"))["access_token"]
    await laptop.post("/api/v1/auth/login", json={"username": "ayse", "password": PASSWORD})

    r = await phone.post("/api/v1/auth/logout-all", headers=bearer(token))
    assert r.status_code == 204
    assert (await phone.post("/api/v1/auth/refresh")).status_code == 401
    assert (await laptop.post("/api/v1/auth/refresh")).status_code == 401


async def test_logout_requires_access_token(client) -> None:  # type: ignore[no-untyped-def]
    await register(client, "ayse")
    assert (await client.post("/api/v1/auth/logout")).status_code == 401
