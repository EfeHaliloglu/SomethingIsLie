"""GET/PATCH/DELETE /me."""

from sqlalchemy import func, select

from app.models import RefreshToken, User
from tests.conftest import PASSWORD, bearer, register


async def test_get_me_hides_secrets(client) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    body = (await client.get("/api/v1/me", headers=bearer(token))).json()
    assert body["username"] == "ayse"
    assert body["polygraph_opt_in"] is True
    assert "password_hash" not in body


async def test_patch_me_toggles_polygraph(client) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    r = await client.patch("/api/v1/me", json={"polygraph_opt_in": False}, headers=bearer(token))
    assert r.status_code == 200
    assert r.json()["polygraph_opt_in"] is False
    assert (await client.get("/api/v1/me", headers=bearer(token))).json()[
        "polygraph_opt_in"
    ] is False


async def test_delete_me_requires_correct_password(client, session) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    bad = await client.request(
        "DELETE", "/api/v1/me", json={"password": "yanlis-parola-123"}, headers=bearer(token)
    )
    assert bad.status_code == 403
    assert await session.scalar(select(func.count()).select_from(User)) == 1


async def test_delete_me_removes_user_and_sessions(client, session) -> None:  # type: ignore[no-untyped-def]
    token = (await register(client, "ayse"))["access_token"]
    r = await client.request(
        "DELETE", "/api/v1/me", json={"password": PASSWORD}, headers=bearer(token)
    )
    assert r.status_code == 204
    assert await session.scalar(select(func.count()).select_from(User)) == 0
    assert await session.scalar(select(func.count()).select_from(RefreshToken)) == 0
    assert (await client.get("/api/v1/me", headers=bearer(token))).status_code == 401
    login = await client.post("/api/v1/auth/login", json={"username": "ayse", "password": PASSWORD})
    assert login.status_code == 401
