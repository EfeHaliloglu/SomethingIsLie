"""Set uçları: bugün, mühürleme, geçmiş set, arşiv, hata bildirimi."""

from datetime import UTC, date, datetime

from sqlalchemy import select

from app.models import CardReport, Submission
from tests.conftest import bearer, make_set, register

TODAY = date(2026, 12, 18)
YESTERDAY = date(2026, 12, 17)
TOMORROW = date(2026, 12, 19)
GOOD = {"confidences": [10, 10, 60, 10, 10], "dwell_ms": [1000, 2000, 14000, 500, 800]}


async def _guest(client) -> None:  # type: ignore[no-untyped-def]
    assert (await client.post("/api/v1/guests")).status_code in (200, 201)


async def test_today_returns_five_cards_without_answer(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY, number=42)
    r = await client.get("/api/v1/sets/today")
    assert r.status_code == 200
    body = r.json()
    assert body["number"] == 42
    assert body["date"] == "2026-12-18"
    assert body["revealed"] is False
    assert body["reveal_at"] == "2026-12-19T06:00:00Z"
    assert [c["position"] for c in body["cards"]] == [1, 2, 3, 4, 5]
    assert set(body["cards"][0]) == {"position", "text", "category"}
    assert body["submission"] is None


async def test_today_before_nine_is_still_yesterdays_set(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, YESTERDAY, number=41)
    await make_set(session, TODAY, number=42)
    clock.set(datetime(2026, 12, 18, 5, 30, tzinfo=UTC))  # İstanbul 08:30
    assert (await client.get("/api/v1/sets/today")).json()["number"] == 41


async def test_today_404_when_no_set_or_not_approved(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    assert (await client.get("/api/v1/sets/today")).status_code == 404
    await make_set(session, TODAY, status="draft")
    assert (await client.get("/api/v1/sets/today")).status_code == 404


async def test_guest_can_seal_once(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY)
    await _guest(client)
    r = await client.post("/api/v1/sets/today/submission", json=GOOD)
    assert r.status_code == 201
    assert r.json()["confidences"] == GOOD["confidences"]
    assert r.json()["dwell_ms"] == GOOD["dwell_ms"]
    assert "score" not in r.json()

    again = await client.post("/api/v1/sets/today/submission", json=GOOD)
    assert again.status_code == 409

    today = (await client.get("/api/v1/sets/today")).json()
    assert today["submission"]["confidences"] == GOOD["confidences"]


async def test_submission_requires_identity(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY)
    r = await client.post("/api/v1/sets/today/submission", json=GOOD)
    assert r.status_code == 401


async def test_submission_validation(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY)
    await _guest(client)
    for bad in (
        {"confidences": [20, 20, 20, 20, 10]},
        {"confidences": [50, 50]},
        {"confidences": [110, -10, 0, 0, 0]},
        {"confidences": [20, 20, 20, 20, 20], "dwell_ms": [1, 2, 3]},
        {"confidences": [20, 20, 20, 20, 20], "dwell_ms": [-1, 0, 0, 0, 0]},
    ):
        assert (await client.post("/api/v1/sets/today/submission", json=bad)).status_code == 422, (
            bad
        )


async def test_user_submission_respects_polygraph_opt_out(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY)
    token = (await register(client, "ayse"))["access_token"]
    await client.patch("/api/v1/me", json={"polygraph_opt_in": False}, headers=bearer(token))
    r = await client.post("/api/v1/sets/today/submission", json=GOOD, headers=bearer(token))
    assert r.status_code == 201
    assert r.json()["dwell_ms"] is None
    row = await session.scalar(select(Submission))
    assert row is not None and row.dwell_ms is None and row.user_id is not None


async def test_past_set_reveals_answer_sources_and_stats(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, YESTERDAY, number=41, lie_position=2)
    clock.set(datetime(2026, 12, 17, 12, 0, tzinfo=UTC))
    await _guest(client)
    await client.post("/api/v1/sets/today/submission", json={"confidences": [10, 60, 10, 10, 10]})

    clock.set(datetime(2026, 12, 18, 12, 0, tzinfo=UTC))
    r = await client.get("/api/v1/sets/2026-12-17")
    assert r.status_code == 200
    body = r.json()
    assert body["revealed"] is True
    assert body["lie_position"] == 2
    lie = body["cards"][1]
    assert lie["is_lie"] is True
    assert lie["true_text"].startswith("GERCEK-METIN")
    assert lie["mutation_type"] == "number"
    assert lie["why_plausible"] == "MAKUL-SIZMAMALI"
    assert body["cards"][0]["why_plausible"] is None
    assert lie["source"]["url"].startswith("https://en.wikipedia.org/")
    assert lie["source"]["oldid"] > 0
    assert body["cards"][0]["is_lie"] is False
    assert body["stats"]["players"] == 1
    assert body["stats"]["fooled_rate"] == 0.0
    assert body["submission"]["score"] == 90.0


async def test_unrevealed_date_endpoint_hides_answer_and_future_is_404(
    client, session, clock
) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY)
    await make_set(session, TOMORROW)
    r = await client.get("/api/v1/sets/2026-12-18")
    assert r.status_code == 200
    assert r.json()["revealed"] is False
    assert "lie_position" not in r.json()
    assert (await client.get("/api/v1/sets/2026-12-19")).status_code == 404
    assert (await client.get("/api/v1/sets/not-a-date")).status_code == 422


async def test_archive_lists_visible_sets_newest_first(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, date(2026, 12, 16), number=40)
    await make_set(session, YESTERDAY, number=41)
    await make_set(session, TODAY, number=42)
    await make_set(session, TOMORROW, number=43)
    await make_set(session, date(2026, 12, 15), number=39, status="rejected")
    r = await client.get("/api/v1/sets")
    assert r.status_code == 200
    items = r.json()["items"]
    assert [i["number"] for i in items] == [42, 41, 40]
    assert items[0]["revealed"] is False and items[1]["revealed"] is True
    assert {"number", "date", "revealed", "played", "score"} <= set(items[0])

    page = (await client.get("/api/v1/sets", params={"limit": 2, "offset": 2})).json()
    assert [i["number"] for i in page["items"]] == [40]
    assert page["total"] == 3


async def test_report_card(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY)
    await _guest(client)
    r = await client.post(
        "/api/v1/sets/2026-12-18/cards/2/report", json={"reason": "Bu bilgi kaynağıyla uyuşmuyor."}
    )
    assert r.status_code == 201
    rep = await session.scalar(select(CardReport))
    assert rep is not None and rep.status == "open" and rep.guest_id is not None
    assert (
        await client.post("/api/v1/sets/2026-12-18/cards/9/report", json={"reason": "x"})
    ).status_code in (404, 422)
    assert (
        await client.post("/api/v1/sets/2026-12-19/cards/1/report", json={"reason": "x"})
    ).status_code == 404


async def test_me_stats_after_reveal(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, date(2026, 12, 16), number=40, lie_position=1)
    await make_set(session, YESTERDAY, number=41, lie_position=2)
    token = (await register(client, "ayse"))["access_token"]
    h = bearer(token)
    clock.set(datetime(2026, 12, 16, 12, 0, tzinfo=UTC))
    await client.post(
        "/api/v1/sets/today/submission", json={"confidences": [70, 10, 10, 5, 5]}, headers=h
    )
    clock.set(datetime(2026, 12, 17, 12, 0, tzinfo=UTC))
    await client.post(
        "/api/v1/sets/today/submission", json={"confidences": [70, 10, 10, 5, 5]}, headers=h
    )

    clock.set(datetime(2026, 12, 18, 12, 0, tzinfo=UTC))
    # Açılış işini tetikle (geçmiş seti görüntülemek de tetikler)
    await client.get("/api/v1/sets/2026-12-16")
    await client.get("/api/v1/sets/2026-12-17")

    r = await client.get("/api/v1/me/stats", headers=h)
    assert r.status_code == 200
    s = r.json()
    assert s["games_scored"] == 2
    assert s["lies_caught"] == 1
    assert s["current_streak"] == 2
    assert s["best_streak"] == 2
    assert s["calibration"]["70"] == [2, 1]
    assert s["mutations"]["number"] == [2, 1]
    assert len(s["history"]) == 2
    assert {"date", "number", "score"} <= set(s["history"][0])
