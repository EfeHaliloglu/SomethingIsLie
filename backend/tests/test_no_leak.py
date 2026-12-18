"""Cevap anahtarı açılış saatinden önce hiçbir uçta görünmez."""

import json
from datetime import UTC, date, datetime

from tests.conftest import LIE_QUOTE, LIE_TRUE_TEXT, bearer, make_set, register

FORBIDDEN_KEYS = {
    "is_lie",
    "true_text",
    "lie_position",
    "mutation_type",
    "why_plausible",
    "source_quote",
    "source",
}
FORBIDDEN_TEXT = (LIE_TRUE_TEXT, LIE_QUOTE, "MAKUL-SIZMAMALI")


def _assert_clean(payload: object) -> None:
    raw = json.dumps(payload, ensure_ascii=False)
    for text in FORBIDDEN_TEXT:
        assert text not in raw, text

    def walk(node: object) -> None:
        if isinstance(node, dict):
            leaked = FORBIDDEN_KEYS & node.keys()
            assert not leaked, leaked
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)

    walk(payload)


async def test_answer_never_leaks_before_reveal(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, date(2026, 12, 18), number=42)
    await make_set(session, date(2026, 12, 19), number=43)
    token = (await register(client, "ayse"))["access_token"]
    h = bearer(token)

    # Açılıştan bir dakika önce (İstanbul 19 Aralık 08:59)
    clock.set(datetime(2026, 12, 19, 5, 59, tzinfo=UTC))
    responses = [
        await client.get("/api/v1/sets/today"),
        await client.get("/api/v1/sets/today", headers=h),
        await client.get("/api/v1/sets/2026-12-18"),
        await client.get("/api/v1/sets/2026-12-18", headers=h),
        await client.get("/api/v1/sets"),
        await client.post(
            "/api/v1/sets/today/submission", json={"confidences": [20] * 5}, headers=h
        ),
        await client.get("/api/v1/sets/today", headers=h),
    ]
    for r in responses:
        assert r.status_code < 300, r.text
        _assert_clean(r.json())

    # Gelecek set hiçbir şekilde görünmez
    assert (await client.get("/api/v1/sets/2026-12-19")).status_code == 404
    archive = (await client.get("/api/v1/sets")).json()
    assert 43 not in [i["number"] for i in archive["items"]]

    # Saat 09:00 olunca açılır
    clock.set(datetime(2026, 12, 19, 6, 0, tzinfo=UTC))
    opened = (await client.get("/api/v1/sets/2026-12-18")).json()
    assert opened["revealed"] is True and opened["lie_position"] == 3
