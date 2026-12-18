"""Giriş hız sınırı: dakikada 5 deneme / IP."""

from collections.abc import Iterator

import pytest

from app.ratelimit import limiter


@pytest.fixture
def limits_on() -> Iterator[None]:
    limiter.reset()
    limiter.enabled = True
    yield
    limiter.enabled = False
    limiter.reset()


async def test_login_is_rate_limited(client, limits_on) -> None:  # type: ignore[no-untyped-def]
    codes = []
    for _ in range(6):
        r = await client.post("/api/v1/auth/login", json={"username": "yok", "password": "x" * 12})
        codes.append(r.status_code)
    assert codes[:5] == [401] * 5
    assert codes[5] == 429
