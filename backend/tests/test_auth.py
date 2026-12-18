"""Kayıt, giriş ve access token doğrulaması."""

import base64
import secrets
import uuid
from datetime import UTC, datetime, timedelta

import jwt
from sqlalchemy import select

from app.config import get_settings
from app.models import User
from tests.conftest import PASSWORD, bearer, register


async def test_register_returns_access_token_and_sets_refresh_cookie(client) -> None:  # type: ignore[no-untyped-def]
    r = await client.post("/api/v1/auth/register", json={"username": "ayse", "password": PASSWORD})
    assert r.status_code == 201
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["expires_in"] == 600
    assert body["user"]["username"] == "ayse"
    assert body["user"]["role"] == "player"
    assert "password_hash" not in body["user"]

    cookie = r.headers["set-cookie"]
    assert cookie.startswith("gy_refresh=")
    low = cookie.lower()
    assert "httponly" in low
    assert "secure" in low
    assert "samesite=strict" in low
    assert "path=/api/v1/auth" in low


async def test_password_is_stored_as_argon2id_hash(client, session) -> None:  # type: ignore[no-untyped-def]
    await register(client, "ayse")
    user = await session.scalar(select(User).where(User.username == "ayse"))
    assert user is not None
    assert user.password_hash.startswith("$argon2id$")
    assert PASSWORD not in user.password_hash


async def test_duplicate_username_is_case_insensitive(client) -> None:  # type: ignore[no-untyped-def]
    await register(client, "Ayse")
    r = await client.post("/api/v1/auth/register", json={"username": "ayse", "password": PASSWORD})
    assert r.status_code == 409


async def test_weak_password_and_bad_username_rejected(client) -> None:  # type: ignore[no-untyped-def]
    r = await client.post("/api/v1/auth/register", json={"username": "ayse", "password": "kisa"})
    assert r.status_code == 422
    r = await client.post("/api/v1/auth/register", json={"username": "a b", "password": PASSWORD})
    assert r.status_code == 422


async def test_login_success_and_uniform_failures(client) -> None:  # type: ignore[no-untyped-def]
    await register(client, "ayse")
    ok = await client.post("/api/v1/auth/login", json={"username": "AYSE", "password": PASSWORD})
    assert ok.status_code == 200
    assert ok.json()["access_token"]
    assert "gy_refresh=" in ok.headers["set-cookie"]

    wrong = await client.post("/api/v1/auth/login", json={"username": "ayse", "password": "x" * 12})
    missing = await client.post(
        "/api/v1/auth/login", json={"username": "yok", "password": "x" * 12}
    )
    assert wrong.status_code == missing.status_code == 401
    assert wrong.json()["detail"] == missing.json()["detail"]


async def test_access_token_grants_me(client) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    r = await client.get("/api/v1/me", headers=bearer(token))
    assert r.status_code == 200
    assert r.json()["username"] == "ayse"
    assert (await client.get("/api/v1/me")).status_code == 401


async def test_token_header_has_kid_and_claims(client) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    assert jwt.get_unverified_header(token)["kid"] == get_settings().jwt_current_kid
    claims = jwt.decode(token, options={"verify_signature": False})
    assert {"sub", "role", "iat", "exp", "jti"} <= claims.keys()
    assert claims["exp"] - claims["iat"] == 600


def _forge(kid: str, key: bytes, **overrides: object) -> str:
    now = datetime.now(UTC)
    payload: dict[str, object] = {
        "sub": str(uuid.uuid4()),
        "role": "admin",
        "iat": now,
        "exp": now + timedelta(minutes=10),
        "jti": "x",
    }
    payload.update(overrides)
    return jwt.encode(payload, key, algorithm="HS256", headers={"kid": kid})


async def test_rejects_tampered_expired_unknown_kid_and_alg_none(client) -> None:  # type: ignore[no-untyped-def]
    data = await register(client, "ayse")
    token = data["access_token"]
    s = get_settings()
    uid = data["user"]["id"]

    tampered = token[:-2] + ("A" if token[-2] != "A" else "B") + token[-1]
    expired = _forge(
        s.jwt_current_kid,
        s.jwt_key_bytes(s.jwt_current_kid),
        sub=uid,
        iat=datetime.now(UTC) - timedelta(minutes=20),
        exp=datetime.now(UTC) - timedelta(minutes=10),
    )
    unknown_kid = _forge("nope", secrets.token_bytes(64), sub=uid)
    none_alg = jwt.encode(
        {"sub": uid, "role": "admin"}, None, algorithm="none", headers={"kid": s.jwt_current_kid}
    )
    wrong_key = _forge(s.jwt_current_kid, secrets.token_bytes(64), sub=uid)

    for bad in (tampered, expired, unknown_kid, none_alg, wrong_key, "garbage"):
        r = await client.get("/api/v1/me", headers=bearer(bad))
        assert r.status_code == 401, bad


async def test_token_signed_with_previous_kid_still_valid(client) -> None:  # type: ignore[no-untyped-def]
    data = await register(client, "ayse")
    s = get_settings()
    old_key = secrets.token_bytes(64)
    s.jwt_keys["old"] = base64.b64encode(old_key).decode()
    try:
        token = _forge("old", old_key, sub=data["user"]["id"], role="player")
        assert (await client.get("/api/v1/me", headers=bearer(token))).status_code == 200
    finally:
        del s.jwt_keys["old"]
    assert (await client.get("/api/v1/me", headers=bearer(token))).status_code == 401


async def test_token_for_deleted_user_rejected(client, session) -> None:  # type: ignore[no-untyped-def]
    s = get_settings()
    token = _forge(s.jwt_current_kid, s.jwt_key_bytes(s.jwt_current_kid), role="player")
    assert (await client.get("/api/v1/me", headers=bearer(token))).status_code == 401
