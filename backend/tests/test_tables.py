"""Masa: arkadaş grubu kurma, katılma, ayrılma ve haftalık sıralama."""

from datetime import UTC, date, datetime

from app.game.reveal import reveal_set
from tests.conftest import bearer, make_set, register

MON = date(2026, 12, 14)  # Pazartesi
TUE = date(2026, 12, 15)
SUN = date(2026, 12, 20)


async def _user(make_client, name: str):  # type: ignore[no-untyped-def]
    c = await make_client()
    token = (await register(c, name))["access_token"]
    c.headers.update(bearer(token))
    return c


async def _create(c, name: str = "Kahve masası") -> dict:  # type: ignore[no-untyped-def,type-arg]
    r = await c.post("/api/v1/tables", json={"name": name})
    assert r.status_code == 201, r.text
    return r.json()  # type: ignore[no-any-return]


async def test_create_requires_account(client) -> None:  # type: ignore[no-untyped-def]
    assert (await client.post("/api/v1/tables", json={"name": "x"})).status_code == 401
    await client.post("/api/v1/guests")
    assert (await client.post("/api/v1/tables", json={"name": "x"})).status_code == 401


async def test_create_and_join_flow(make_client, clock) -> None:  # type: ignore[no-untyped-def]
    ayse = await _user(make_client, "ayse")
    table = await _create(ayse)
    code = table["code"]
    assert len(code) == 8 and code.isalnum() and code.isupper()
    assert table["is_owner"] is True
    assert table["member_count"] == 1

    mehmet = await _user(make_client, "mehmet")
    # Üye olmayan masayı göremez; var olduğu da sızmaz.
    assert (await mehmet.get(f"/api/v1/tables/{code}")).status_code == 404

    joined = await mehmet.post(f"/api/v1/tables/{code.lower()}/join")
    assert joined.status_code == 200
    assert joined.json()["member_count"] == 2
    assert joined.json()["is_owner"] is False
    # Tekrar katılmak zararsız.
    assert (await mehmet.post(f"/api/v1/tables/{code}/join")).json()["member_count"] == 2

    mine = (await mehmet.get("/api/v1/tables")).json()
    assert [t["code"] for t in mine] == [code]

    assert (await mehmet.post("/api/v1/tables/ZZZZZZZZ/join")).status_code == 404


async def test_name_validation(make_client) -> None:  # type: ignore[no-untyped-def]
    ayse = await _user(make_client, "ayse")
    assert (await ayse.post("/api/v1/tables", json={"name": "   "})).status_code == 422
    assert (await ayse.post("/api/v1/tables", json={"name": "x" * 41})).status_code == 422
    assert (await _create(ayse, "  Ofis  "))["name"] == "Ofis"


async def test_weekly_ranking_counts_only_revealed_sets(make_client, session, clock) -> None:  # type: ignore[no-untyped-def]
    mon = await make_set(session, MON, lie_position=3)
    tue = await make_set(session, TUE, lie_position=1)

    ayse = await _user(make_client, "ayse")
    mehmet = await _user(make_client, "mehmet")
    zeynep = await _user(make_client, "zeynep")  # masada, hiç oynamıyor
    yabanci = await _user(make_client, "yabanci")  # masada değil, oynuyor
    code = (await _create(ayse))["code"]
    for c in (mehmet, zeynep):
        assert (await c.post(f"/api/v1/tables/{code}/join")).status_code == 200

    # Pazartesi seti: ayse yakalar (90), mehmet kanar (40), yabancı yakalar.
    clock.set(datetime(2026, 12, 14, 12, 0, tzinfo=UTC))
    for c, conf in (
        (ayse, [10, 10, 60, 10, 10]),
        (mehmet, [60, 10, 10, 10, 10]),
        (yabanci, [0, 0, 100, 0, 0]),
    ):
        r = await c.post("/api/v1/sets/today/submission", json={"confidences": conf})
        assert r.status_code == 201, r.text

    # Salı seti oynanıyor ama henüz açılmadı: sıralamaya girmez.
    clock.set(datetime(2026, 12, 15, 12, 0, tzinfo=UTC))
    assert await reveal_set(session, mon.id, clock.now) is True
    r = await mehmet.post("/api/v1/sets/today/submission", json={"confidences": [100, 0, 0, 0, 0]})
    assert r.status_code == 201

    body = (await ayse.get(f"/api/v1/tables/{code}")).json()
    assert body["week_start"] == "2026-12-14"
    assert body["week_end"] == "2026-12-20"
    assert body["revealed_sets"] == 1
    rows = [(m["username"], m["total_score"], m["games"], m["rank"]) for m in body["members"]]
    assert rows == [("ayse", 90.0, 1, 1), ("mehmet", 40.0, 1, 2), ("zeynep", 0.0, 0, 3)]
    assert [m["is_me"] for m in body["members"]] == [True, False, False]
    # Hiçbir alan açılmamış setin cevabını ya da gönderimini taşımaz.
    assert "confidences" not in str(body)

    # Salı seti açılınca (zamanlayıcı gecikmiş olsa bile) mehmet 100 alır ve öne geçer.
    clock.set(datetime(2026, 12, 16, 7, 0, tzinfo=UTC))
    body = (await zeynep.get(f"/api/v1/tables/{code}")).json()
    assert body["revealed_sets"] == 2
    rows = [(m["username"], m["total_score"], m["games"], m["rank"]) for m in body["members"]]
    assert rows == [("mehmet", 140.0, 2, 1), ("ayse", 90.0, 1, 2), ("zeynep", 0.0, 0, 3)]
    _ = tue


async def test_default_week_is_latest_revealed_day(make_client, session, clock) -> None:  # type: ignore[no-untyped-def]
    ayse = await _user(make_client, "ayse")
    code = (await _create(ayse))["code"]
    # Pazartesi 21 Aralık 10.00: son açılan set Pazar 20 Aralık -> geçen hafta gösterilir.
    clock.set(datetime(2026, 12, 21, 7, 0, tzinfo=UTC))
    body = (await ayse.get(f"/api/v1/tables/{code}")).json()
    assert body["week_start"] == "2026-12-14"
    # İstenen hafta herhangi bir günle verilebilir, Pazartesi'ye yuvarlanır.
    body = (await ayse.get(f"/api/v1/tables/{code}", params={"week": "2026-12-24"})).json()
    assert body["week_start"] == "2026-12-21"
    assert (await ayse.get(f"/api/v1/tables/{code}", params={"week": "dün"})).status_code == 422
    _ = SUN


async def test_ties_share_rank(make_client, session, clock) -> None:  # type: ignore[no-untyped-def]
    mon = await make_set(session, MON, lie_position=3)
    a = await _user(make_client, "ayse")
    b = await _user(make_client, "bora")
    c = await _user(make_client, "cem")
    code = (await _create(a))["code"]
    for x in (b, c):
        await x.post(f"/api/v1/tables/{code}/join")
    clock.set(datetime(2026, 12, 14, 12, 0, tzinfo=UTC))
    for x, conf in ((a, [20] * 5), (b, [20] * 5), (c, [60, 10, 10, 10, 10])):
        await x.post("/api/v1/sets/today/submission", json={"confidences": conf})
    clock.set(datetime(2026, 12, 15, 7, 0, tzinfo=UTC))
    await reveal_set(session, mon.id, clock.now)
    members = (await c.get(f"/api/v1/tables/{code}")).json()["members"]
    assert [(m["username"], m["rank"]) for m in members] == [("ayse", 1), ("bora", 1), ("cem", 3)]


async def test_leave_transfers_ownership_and_last_one_deletes(make_client) -> None:  # type: ignore[no-untyped-def]
    ayse = await _user(make_client, "ayse")
    mehmet = await _user(make_client, "mehmet")
    code = (await _create(ayse))["code"]
    await mehmet.post(f"/api/v1/tables/{code}/join")

    assert (await ayse.delete(f"/api/v1/tables/{code}/members/me")).status_code == 204
    assert (await ayse.get(f"/api/v1/tables/{code}")).status_code == 404
    body = (await mehmet.get(f"/api/v1/tables/{code}")).json()
    assert body["is_owner"] is True
    assert [m["username"] for m in body["members"]] == ["mehmet"]

    assert (await mehmet.delete(f"/api/v1/tables/{code}/members/me")).status_code == 204
    assert (await mehmet.post(f"/api/v1/tables/{code}/join")).status_code == 404


async def test_owner_can_remove_member(make_client) -> None:  # type: ignore[no-untyped-def]
    ayse = await _user(make_client, "ayse")
    mehmet = await _user(make_client, "mehmet")
    zeynep = await _user(make_client, "zeynep")
    code = (await _create(ayse))["code"]
    for c in (mehmet, zeynep):
        await c.post(f"/api/v1/tables/{code}/join")

    assert (await mehmet.delete(f"/api/v1/tables/{code}/members/zeynep")).status_code == 403
    assert (await ayse.delete(f"/api/v1/tables/{code}/members/zeynep")).status_code == 204
    assert (await zeynep.get(f"/api/v1/tables/{code}")).status_code == 404
    assert (await ayse.delete(f"/api/v1/tables/{code}/members/kimse")).status_code == 404
    # Sahip kendini bu uçla çıkaramaz (members/me kullanılır).
    assert (await ayse.delete(f"/api/v1/tables/{code}/members/ayse")).status_code == 400


async def test_limits(make_client, monkeypatch) -> None:  # type: ignore[no-untyped-def]
    from app.api import tables

    monkeypatch.setattr(tables, "MAX_MEMBERS", 2)
    monkeypatch.setattr(tables, "MAX_TABLES_PER_USER", 2)
    ayse = await _user(make_client, "ayse")
    code = (await _create(ayse, "bir"))["code"]
    await _create(ayse, "iki")
    assert (await ayse.post("/api/v1/tables", json={"name": "üç"})).status_code == 409

    mehmet = await _user(make_client, "mehmet")
    zeynep = await _user(make_client, "zeynep")
    assert (await mehmet.post(f"/api/v1/tables/{code}/join")).status_code == 200
    assert (await zeynep.post(f"/api/v1/tables/{code}/join")).status_code == 409


async def test_deleted_account_leaves_tables(make_client) -> None:  # type: ignore[no-untyped-def]
    from tests.conftest import PASSWORD

    ayse = await _user(make_client, "ayse")
    mehmet = await _user(make_client, "mehmet")
    code = (await _create(ayse))["code"]
    await mehmet.post(f"/api/v1/tables/{code}/join")
    r = await ayse.request("DELETE", "/api/v1/me", json={"password": PASSWORD})
    assert r.status_code == 204
    body = (await mehmet.get(f"/api/v1/tables/{code}")).json()
    assert [m["username"] for m in body["members"]] == ["mehmet"]
    assert body["is_owner"] is True
