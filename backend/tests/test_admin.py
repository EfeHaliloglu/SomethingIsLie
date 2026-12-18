"""Admin uçları testleri: yetki, set yönetimi, raporlar, üretim tetikleme, özet."""

import uuid
from datetime import UTC, date, datetime, timedelta

import pytest
from sqlalchemy import update

from app.api import admin as admin_api
from app.config import get_settings
from app.models import CardReport, GenerationRun, User
from app.security.api_keys import generate_key
from app.security.passwords import hash_password_sync
from tests.conftest import bearer, make_set, register

TODAY = date(2026, 12, 18)  # clock fikstürü: 2026-12-18 12:00 UTC -> İstanbul 15:00


async def _make_admin_token(client, session, username: str = "yonetici") -> tuple[str, uuid.UUID]:  # type: ignore[no-untyped-def]
    reg = await register(client, username)
    user_id = uuid.UUID(reg["user"]["id"])
    await session.execute(update(User).where(User.id == user_id).values(role="admin"))
    await session.commit()
    return reg["access_token"], user_id


async def test_admin_access_control(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    # Anonim -> 401
    assert (await client.get("/api/v1/admin/overview")).status_code == 401
    assert (await client.get("/api/v1/admin/sets")).status_code == 401

    # Normal oyuncu -> 403
    player_token = (await register(client, "oyuncu"))["access_token"]
    assert (
        await client.get("/api/v1/admin/overview", headers=bearer(player_token))
    ).status_code == 403

    # read:public API anahtarı -> 403
    pub_key = (
        await client.post("/api/v1/me/api-keys", json={"name": "bot"}, headers=bearer(player_token))
    ).json()["key"]
    assert (
        await client.get("/api/v1/admin/overview", headers={"X-API-Key": pub_key})
    ).status_code == 403

    # Admin kullanıcı -> 200
    admin_token, _ = await _make_admin_token(client, session, "admin1")
    r_user = await client.get("/api/v1/admin/overview", headers=bearer(admin_token))
    assert r_user.status_code == 200

    # Önyükleme admin API anahtarı -> 200
    full_key = generate_key().full_key
    settings = get_settings()
    settings.admin_api_key_hash = hash_password_sync(full_key)
    try:
        r_key = await client.get("/api/v1/admin/overview", headers={"X-API-Key": full_key})
        assert r_key.status_code == 200
    finally:
        settings.admin_api_key_hash = None


async def test_list_and_get_sets_ordering_and_filter(client, session) -> None:  # type: ignore[no-untyped-def]
    admin_token, _ = await _make_admin_token(client, session)
    s3 = await make_set(session, TODAY + timedelta(days=3), number=103, status="draft")
    s1 = await make_set(session, TODAY + timedelta(days=1), number=101, status="approved")
    s2 = await make_set(session, TODAY + timedelta(days=2), number=102, status="draft")

    r_all = await client.get("/api/v1/admin/sets", headers=bearer(admin_token))
    assert r_all.status_code == 200
    body = r_all.json()
    assert body["total"] == 3
    assert [item["number"] for item in body["items"]] == [101, 102, 103]

    # Admin kart alanları görünür olmalı
    first_cards = body["items"][0]["cards"]
    assert len(first_cards) == 5
    lie_card = next(c for c in first_cards if c["is_lie"])
    assert lie_card["true_text"] is not None
    assert lie_card["why_plausible"] == "MAKUL-SIZMAMALI"
    assert lie_card["source"]["oldid"] > 0

    # Durum filtresi + sayfalama
    r_drafts = await client.get(
        "/api/v1/admin/sets",
        params={"status": "draft", "limit": 1, "offset": 1},
        headers=bearer(admin_token),
    )
    assert r_drafts.status_code == 200
    assert r_drafts.json()["total"] == 2
    assert [item["id"] for item in r_drafts.json()["items"]] == [str(s3.id)]

    # Tekil set ve 404
    r_one = await client.get(f"/api/v1/admin/sets/{s2.id}", headers=bearer(admin_token))
    assert r_one.status_code == 200
    assert r_one.json()["id"] == str(s2.id)
    assert r_one.json()["number"] == s2.number

    r_missing = await client.get(f"/api/v1/admin/sets/{uuid.uuid4()}", headers=bearer(admin_token))
    assert r_missing.status_code == 404
    assert s1.id is not None


async def test_patch_set_approve_reject_and_actor_attribution(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    admin_token, admin_id = await _make_admin_token(client, session)
    draft_a = await make_set(session, TODAY + timedelta(days=1), number=201, status="draft")
    draft_b = await make_set(session, TODAY + timedelta(days=2), number=202, status="draft")

    # Kullanıcı onayı -> approved_by = admin_id
    r_app = await client.patch(
        f"/api/v1/admin/sets/{draft_a.id}",
        json={"action": "approve"},
        headers=bearer(admin_token),
    )
    assert r_app.status_code == 200
    assert r_app.json()["status"] == "approved"
    assert r_app.json()["approved_at"] is not None

    await session.refresh(draft_a)
    assert draft_a.approved_by == admin_id
    assert draft_a.approved_at == clock.now

    # Reddet -> rejected, tekrar onayla -> approved
    r_rej = await client.patch(
        f"/api/v1/admin/sets/{draft_a.id}",
        json={"action": "reject"},
        headers=bearer(admin_token),
    )
    assert r_rej.status_code == 200
    assert r_rej.json()["status"] == "rejected"

    r_reapp = await client.patch(
        f"/api/v1/admin/sets/{draft_a.id}",
        json={"action": "approve"},
        headers=bearer(admin_token),
    )
    assert r_reapp.status_code == 200
    assert r_reapp.json()["status"] == "approved"

    # API anahtarıyla onay -> approved_by = None
    full_key = generate_key().full_key
    settings = get_settings()
    settings.admin_api_key_hash = hash_password_sync(full_key)
    try:
        r_key_app = await client.patch(
            f"/api/v1/admin/sets/{draft_b.id}",
            json={"action": "approve"},
            headers={"X-API-Key": full_key},
        )
        assert r_key_app.status_code == 200
        assert r_key_app.json()["status"] == "approved"
    finally:
        settings.admin_api_key_hash = None

    await session.refresh(draft_b)
    assert draft_b.approved_by is None
    assert draft_b.approved_at == clock.now


async def test_patch_set_card_edits_and_guards(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    admin_token, _ = await _make_admin_token(client, session)
    future_draft = await make_set(
        session, TODAY + timedelta(days=5), number=301, lie_position=3, status="draft"
    )
    today_set = await make_set(session, TODAY, number=302, status="approved")
    published_set = await make_set(
        session, TODAY - timedelta(days=1), number=303, status="published"
    )
    revealed_set = await make_set(session, TODAY - timedelta(days=2), number=304, status="revealed")

    valid_text = (
        "Ahtapotların üç kalbi vardır ve kanları bakır içeren hemosiyanin sayesinde mavidir."
    )
    assert 60 <= len(valid_text) <= 220

    # Gelecek taslakta kart metni, kategori ve yalan kartının true_text'i düzenlenebilir
    r_ok = await client.patch(
        f"/api/v1/admin/sets/{future_draft.id}",
        json={
            "cards": [
                {"position": 1, "text": valid_text, "category": "uzay"},
                {"position": 3, "true_text": "Güncellenmiş gerçek açıklama."},
            ]
        },
        headers=bearer(admin_token),
    )
    assert r_ok.status_code == 200
    cards = {c["position"]: c for c in r_ok.json()["cards"]}
    assert cards[1]["text"] == valid_text
    assert cards[1]["category"] == "uzay"
    assert cards[3]["true_text"] == "Güncellenmiş gerçek açıklama."

    # Doğru karta true_text yazmak -> 422
    r_bad_truth = await client.patch(
        f"/api/v1/admin/sets/{future_draft.id}",
        json={"cards": [{"position": 1, "true_text": "Doğru kartta olmamalı"}]},
        headers=bearer(admin_token),
    )
    assert r_bad_truth.status_code == 422

    # Kısa metin (<60) -> 422
    r_short = await client.patch(
        f"/api/v1/admin/sets/{future_draft.id}",
        json={"cards": [{"position": 1, "text": "Çok kısa metin"}]},
        headers=bearer(admin_token),
    )
    assert r_short.status_code == 422

    # Yayın günü gelmiş sette metin düzenleme -> 409
    r_today_edit = await client.patch(
        f"/api/v1/admin/sets/{today_set.id}",
        json={"cards": [{"position": 1, "text": valid_text}]},
        headers=bearer(admin_token),
    )
    assert r_today_edit.status_code == 409

    # Published sette hem metin düzenleme hem durum geçişi -> 409
    r_pub_edit = await client.patch(
        f"/api/v1/admin/sets/{published_set.id}",
        json={"cards": [{"position": 1, "text": valid_text}]},
        headers=bearer(admin_token),
    )
    assert r_pub_edit.status_code == 409
    r_pub_reject = await client.patch(
        f"/api/v1/admin/sets/{published_set.id}",
        json={"action": "reject"},
        headers=bearer(admin_token),
    )
    assert r_pub_reject.status_code == 409

    # Revealed sette her düzenleme -> 409
    r_rev = await client.patch(
        f"/api/v1/admin/sets/{revealed_set.id}",
        json={"action": "reject"},
        headers=bearer(admin_token),
    )
    assert r_rev.status_code == 409
    r_rev_card = await client.patch(
        f"/api/v1/admin/sets/{revealed_set.id}",
        json={"cards": [{"position": 1, "category": "tarih"}]},
        headers=bearer(admin_token),
    )
    assert r_rev_card.status_code == 409


async def test_reports_list_accept_correction_note_and_dismiss(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    admin_token, _ = await _make_admin_token(client, session, "admin_rep")
    player_token = (await register(client, "bildirici"))["access_token"]

    # Bugünün açılmamış seti
    dset = await make_set(session, TODAY, number=401, lie_position=3, status="approved")

    r_create1 = await client.post(
        f"/api/v1/sets/{TODAY.isoformat()}/cards/3/report",
        json={"reason": "Kaynak tarih hatalı görünüyor"},
        headers=bearer(player_token),
    )
    assert r_create1.status_code == 201
    report1_id = r_create1.json()["id"]

    r_create2 = await client.post(
        f"/api/v1/sets/{TODAY.isoformat()}/cards/1/report",
        json={"reason": "İmla hatası var"},
        headers=bearer(player_token),
    )
    assert r_create2.status_code == 201
    report2_id = r_create2.json()["id"]

    # Admin açılmamış sette bile is_lie dahil tüm alanları görür
    r_list = await client.get("/api/v1/admin/reports", headers=bearer(admin_token))
    assert r_list.status_code == 200
    reports = {item["id"]: item for item in r_list.json()}
    assert len(reports) == 2
    assert reports[report1_id]["set_date"] == TODAY.isoformat()
    assert reports[report1_id]["set_number"] == 401
    assert reports[report1_id]["card_position"] == 3
    assert reports[report1_id]["is_lie"] is True
    assert reports[report2_id]["is_lie"] is False

    # Kabul + düzeltme notu -> sete yazılır
    note = "3. karttaki tarih kaynağı gözden geçirildi ve düzeltildi."
    r_accept = await client.patch(
        f"/api/v1/admin/reports/{report1_id}",
        json={"status": "accepted", "correction_note": note},
        headers=bearer(admin_token),
    )
    assert r_accept.status_code == 200
    assert r_accept.json()["status"] == "accepted"

    r_set = await client.get(f"/api/v1/admin/sets/{dset.id}", headers=bearer(admin_token))
    assert r_set.status_code == 200
    assert r_set.json()["correction_note"] == note

    # Reddedilen rapor correction_note'u değiştirmez
    r_dismiss = await client.patch(
        f"/api/v1/admin/reports/{report2_id}",
        json={"status": "dismissed", "correction_note": "Yazılmamalı"},
        headers=bearer(admin_token),
    )
    assert r_dismiss.status_code == 200
    assert r_dismiss.json()["status"] == "dismissed"

    r_set_after = await client.get(f"/api/v1/admin/sets/{dset.id}", headers=bearer(admin_token))
    assert r_set_after.json()["correction_note"] == note

    # Açık rapor kalmamış olmalı
    assert (await client.get("/api/v1/admin/reports", headers=bearer(admin_token))).json() == []
    assert (
        len(
            (
                await client.get(
                    "/api/v1/admin/reports",
                    params={"status": "accepted"},
                    headers=bearer(admin_token),
                )
            ).json()
        )
        == 1
    )


async def test_overview_counts_and_last_run(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    admin_token, admin_id = await _make_admin_token(client, session)

    # Boş başlangıç
    r_empty = await client.get("/api/v1/admin/overview", headers=bearer(admin_token))
    assert r_empty.status_code == 200
    assert r_empty.json() == {
        "approved_ahead": 0,
        "drafts": 0,
        "open_reports": 0,
        "last_run": None,
    }

    # Bugün (sayılmamalı), +1 ve +2 approved (sayılmalı = 2), +3 ve +4 draft (= 2)
    today_set = await make_set(session, TODAY, number=500, status="approved")
    await make_set(session, TODAY + timedelta(days=1), number=501, status="approved")
    await make_set(session, TODAY + timedelta(days=2), number=502, status="approved")
    await make_set(session, TODAY + timedelta(days=3), number=503, status="draft")
    await make_set(session, TODAY + timedelta(days=4), number=504, status="draft")

    session.add(
        CardReport(
            card_id=today_set.cards[0].id,
            user_id=admin_id,
            reason="Açık bildirim",
            status="open",
        )
    )
    session.add(
        CardReport(
            card_id=today_set.cards[1].id,
            user_id=admin_id,
            reason="Kapalı bildirim",
            status="dismissed",
        )
    )
    older_run = GenerationRun(
        started_at=datetime(2026, 12, 17, 10, 0, tzinfo=UTC),
        finished_at=datetime(2026, 12, 17, 10, 5, tzinfo=UTC),
        status="succeeded",
        trigger="scheduled",
        sets_created=7,
        tokens_in=1000,
        tokens_out=500,
        log=[],
    )
    newer_run = GenerationRun(
        started_at=datetime(2026, 12, 18, 10, 0, tzinfo=UTC),
        finished_at=datetime(2026, 12, 18, 10, 3, tzinfo=UTC),
        status="partial",
        trigger="manual",
        sets_created=3,
        tokens_in=600,
        tokens_out=250,
        log=[{"step": "done"}],
    )
    session.add_all([older_run, newer_run])
    await session.commit()

    r = await client.get("/api/v1/admin/overview", headers=bearer(admin_token))
    assert r.status_code == 200
    body = r.json()
    assert body["approved_ahead"] == 2
    assert body["drafts"] == 2
    assert body["open_reports"] == 1
    assert body["last_run"]["id"] == str(newer_run.id)
    assert body["last_run"]["sets_created"] == 3
    assert "log" not in body["last_run"]


async def test_generate_and_runs_endpoints(
    client, session, monkeypatch: pytest.MonkeyPatch
) -> None:  # type: ignore[no-untyped-def]
    admin_token, _ = await _make_admin_token(client, session)
    called: list[tuple[uuid.UUID, int]] = []

    async def fake_execute_run(run_id: uuid.UUID, days: int) -> None:
        called.append((run_id, days))

    monkeypatch.setattr(admin_api, "execute_run", fake_execute_run)

    r_gen = await client.post(
        "/api/v1/admin/generate", json={"days": 5}, headers=bearer(admin_token)
    )
    assert r_gen.status_code == 202
    run_id = uuid.UUID(r_gen.json()["run_id"])
    assert called == [(run_id, 5)]

    # Süren koşu varken ikinci tetikleme -> 409
    r_dup = await client.post("/api/v1/admin/generate", json={}, headers=bearer(admin_token))
    assert r_dup.status_code == 409

    # Sınır dışı days -> 422
    assert (
        await client.post("/api/v1/admin/generate", json={"days": 15}, headers=bearer(admin_token))
    ).status_code == 422

    # İkinci koşuyu daha yeni zamanla ekle ve sıralamayı kontrol et
    second = GenerationRun(
        started_at=datetime(2026, 12, 19, 12, 0, tzinfo=UTC),
        status="succeeded",
        trigger="scheduled",
        sets_created=7,
        tokens_in=2000,
        tokens_out=800,
        log=[{"msg": "ok", "sets": 7}],
    )
    session.add(second)
    await session.commit()

    r_runs = await client.get("/api/v1/admin/runs", headers=bearer(admin_token))
    assert r_runs.status_code == 200
    runs = r_runs.json()
    assert len(runs) == 2
    assert runs[0]["id"] == str(second.id)
    assert runs[1]["id"] == str(run_id)
    assert "log" not in runs[0]

    r_detail = await client.get(f"/api/v1/admin/runs/{second.id}", headers=bearer(admin_token))
    assert r_detail.status_code == 200
    assert r_detail.json()["log"] == [{"msg": "ok", "sets": 7}]

    r_missing = await client.get(f"/api/v1/admin/runs/{uuid.uuid4()}", headers=bearer(admin_token))
    assert r_missing.status_code == 404


async def test_rejected_set_frees_its_date_and_approve_conflict(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    admin_token, _ = await _make_admin_token(client, session)
    future = TODAY + timedelta(days=3)
    old = await make_set(session, future, number=50, status="draft")
    r = await client.patch(
        f"/api/v1/admin/sets/{old.id}", json={"action": "reject"}, headers=bearer(admin_token)
    )
    assert r.status_code == 200 and r.json()["status"] == "rejected"

    # Aynı tarih ve numarayla yeni taslak artık eklenebilir
    new = await make_set(session, future, number=50, status="draft")
    # Reddedileni yeniden onaylamak etkin setle çakışır -> 409
    r = await client.patch(
        f"/api/v1/admin/sets/{old.id}", json={"action": "approve"}, headers=bearer(admin_token)
    )
    assert r.status_code == 409
    r = await client.patch(
        f"/api/v1/admin/sets/{new.id}", json={"action": "approve"}, headers=bearer(admin_token)
    )
    assert r.status_code == 200 and r.json()["status"] == "approved"
