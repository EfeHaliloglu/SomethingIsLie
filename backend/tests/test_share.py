"""Paylaşım görseli ve önizleme sayfası: cevap sızdırmaz, açılıştan sonra puan gösterir."""

import io
from datetime import UTC, date, datetime

from PIL import Image

from app.game.calibration import calibration_error, calibration_grade
from tests.conftest import LIE_QUOTE, LIE_TRUE_TEXT, bearer, make_set, register

TODAY = date(2026, 12, 18)
CONF = {"confidences": [10, 10, 60, 10, 10]}  # yalan 3. kartta (make_set varsayılanı)


async def _seal(client) -> tuple[str, str]:  # type: ignore[no-untyped-def]
    reg = await register(client, "paylasan")
    r = await client.post(
        "/api/v1/sets/today/submission", json=CONF, headers=bearer(reg["access_token"])
    )
    assert r.status_code == 201
    return r.json()["id"], reg["access_token"]


async def test_share_before_reveal_has_no_score_or_answer(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    dset = await make_set(session, TODAY, number=42)
    sid, _ = await _seal(client)

    img = await client.get(f"/api/v1/share/{TODAY}/{sid}.png")
    assert img.status_code == 200
    assert img.headers["content-type"] == "image/png"
    assert img.headers["cache-control"] == "public, max-age=300"
    assert Image.open(io.BytesIO(img.content)).size == (1200, 630)

    page = await client.get(f"/api/v1/share/{TODAY}/{sid}")
    assert page.status_code == 200
    body = page.text
    assert "Günün Yalanı #42" in body
    assert f"/api/v1/share/{TODAY}/{sid}.png" in body
    assert "puan" not in body
    for card in dset.cards:
        assert card.text not in body
    assert LIE_TRUE_TEXT not in body and LIE_QUOTE not in body
    assert "default-src 'none'" in page.headers["content-security-policy"]


async def test_share_after_reveal_shows_score_and_links_to_dossier(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY, number=42)
    sid, _ = await _seal(client)
    clock.set(datetime(2026, 12, 19, 7, 0, tzinfo=UTC))  # 10.00 İstanbul: açılmış

    page = await client.get(f"/api/v1/share/{TODAY}/{sid}")
    assert page.status_code == 200
    assert "puan" in page.text
    assert f"/dosya/{TODAY}" in page.text
    img = await client.get(f"/api/v1/share/{TODAY}/{sid}.png")
    assert img.headers["cache-control"] == "public, max-age=86400"


async def test_share_unknown_or_mismatched_is_404(client, session, clock) -> None:  # type: ignore[no-untyped-def]
    await make_set(session, TODAY, number=42)
    await make_set(session, date(2026, 12, 17), number=41)
    sid, _ = await _seal(client)
    assert (await client.get(f"/api/v1/share/2026-12-17/{sid}.png")).status_code == 404
    assert (
        await client.get("/api/v1/share/2026-12-18/00000000-0000-0000-0000-000000000000.png")
    ).status_code == 404
    assert (await client.get(f"/api/v1/share/2026-12-25/{sid}")).status_code == 404


def test_calibration_grade() -> None:
    perfect = {"0": [8, 0], "90": [2, 2]}  # %0'a verilen hiç yalan değil, %90+ hep yalan
    assert calibration_error(perfect) is not None
    assert calibration_grade(perfect, games=3) in {"A+", "A"}
    awful = {"90": [10, 0]}
    assert calibration_grade(awful, games=5) == "D"
    assert calibration_grade(perfect, games=2) is None
    assert calibration_error({}) is None
