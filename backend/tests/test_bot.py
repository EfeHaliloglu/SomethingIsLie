"""Herkese açık Telegram botu birim testleri (ağ yok; `httpx.MockTransport`)."""

from __future__ import annotations

import ast
import asyncio
import base64
import json
import secrets
from datetime import UTC, datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import httpx
import pytest

from app.bot import messages
from app.bot.client import ApiAuthError, ApiClient
from app.bot.main import BotRunner, run
from app.bot.store import BotStore
from app.bot.telegram import TelegramClient, TelegramError, TelegramRateLimitError
from app.config import Settings

ISTANBUL = ZoneInfo("Europe/Istanbul")
ORIGIN = "https://gununyalani.example"


def _sample_today_payload(*, include_sneaky_secrets: bool = False) -> dict[str, Any]:
    cards: list[dict[str, Any]] = [
        {"position": 1, "category": "doga", "text": "Ahtapotların üç kalbi vardır."},
        {"position": 2, "category": "uzay", "text": "Venüs'te bir gün bir yıldan uzundur."},
        {
            "position": 3,
            "category": "cografya",
            "text": "Baykal Gölü <en geniş> & en sığ tatlı su gölüdür.",
        },
        {"position": 4, "category": "tarih", "text": "Oxford Üniversitesi Azteklerden eskidir."},
        {"position": 5, "category": "bilim", "text": "Ses su altında havadan hızlı yayılır."},
    ]
    if include_sneaky_secrets:
        cards[2]["is_lie"] = True
        cards[2]["true_text"] = "SIZMAMALI-GERCEK-METIN-123"
        cards[2]["why_plausible"] = "SIZMAMALI-MAKUL-456"
        cards[2]["source_quote"] = "SIZMAMALI-ALINTI-789"
    payload: dict[str, Any] = {
        "number": 42,
        "date": "2026-12-19",
        "revealed": False,
        "reveal_at": "2026-12-20T06:00:00Z",  # 20.12.2026 09:00 Europe/Istanbul
        "cards": cards,
        "submission": None,
    }
    if include_sneaky_secrets:
        payload["lie_position"] = 3
    return payload


def _sample_revealed_payload(*, with_stats: bool = True) -> dict[str, Any]:
    return {
        "number": 41,
        "date": "2026-12-18",
        "revealed": True,
        "lie_position": 3,
        "cards": [
            {
                "position": 1,
                "category": "doga",
                "text": "Doğru kart 1.",
                "is_lie": False,
                "true_text": None,
                "mutation_type": None,
                "why_plausible": None,
                "source_quote": "q1",
                "source": {
                    "lang": "en",
                    "title": "Octopus",
                    "url": "https://en.wikipedia.org/w/index.php?title=Octopus&oldid=111",
                    "oldid": 111,
                },
            },
            {
                "position": 3,
                "category": "cografya",
                "text": "Baykal <en geniş> & en sığ göldür.",
                "is_lie": True,
                "true_text": "Baykal hacim bakımından <en büyük> & en derin tatlı su gölüdür.",
                "mutation_type": "superlative",
                "why_plausible": None,
                "source_quote": "largest by volume",
                "source": {
                    "lang": "en",
                    "title": "Lake <Baikal> & Siberia",
                    "url": "https://en.wikipedia.org/w/index.php?title=Lake_Baikal&oldid=1390521561",
                    "oldid": 1390521561,
                },
            },
        ],
        "correction_note": None,
        "stats": (
            {
                "players": 120,
                "fooled_rate": 0.55,
                "avg_score": 68.4,
                "avg_confidences": [10.0, 15.0, 45.0, 15.0, 15.0],
                "most_suspected_truth_position": 2,
                "avg_dwell_ms": None,
            }
            if with_stats
            else None
        ),
        "submission": None,
    }


def _make_test_settings(tmp_path: Path, **overrides: Any) -> Settings:
    key_b64 = base64.b64encode(secrets.token_bytes(64)).decode("ascii")
    defaults: dict[str, Any] = {
        "app_env": "test",
        "database_url": "postgresql+asyncpg://gy:test@localhost:5432/gy",
        "jwt_keys": {"t1": key_b64},
        "jwt_current_kid": "t1",
        "public_origin": ORIGIN,
        "bot_api_base": "http://api.test",
        "bot_state_path": str(tmp_path / "bot-state.json"),
    }
    defaults.update(overrides)
    return Settings(**defaults)


# --- Mimari yalıtım testi ---------------------------------------------------


def test_bot_package_never_imports_db_or_models() -> None:
    bot_dir = Path(__file__).resolve().parents[1] / "app" / "bot"
    forbidden = ("app.models", "app.db", "sqlalchemy", "asyncpg", "alembic")
    py_files = list(bot_dir.glob("*.py"))
    assert py_files

    for file_path in py_files:
        tree = ast.parse(file_path.read_text(encoding="utf-8"), filename=str(file_path))
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    assert not alias.name.startswith(forbidden), f"{file_path}: {alias.name}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                assert not node.module.startswith(forbidden), f"{file_path}: {node.module}"


# --- messages.py testleri ---------------------------------------------------


def test_format_today_set_excludes_secret_fields_and_escapes_html() -> None:
    payload = _sample_today_payload(include_sneaky_secrets=True)
    now = datetime(2026, 12, 19, 10, 0, tzinfo=ISTANBUL)

    out = messages.format_today_set(payload, ORIGIN, now=now)

    assert "Dosya No. 42 · 19.12.2026" in out
    assert "<b>1.</b> [DOĞA] Ahtapotların üç kalbi vardır." in out
    assert "<b>3.</b> [COĞRAFYA] Baykal Gölü &lt;en geniş&gt; &amp; en sığ tatlı su gölüdür." in out
    assert "<b>5.</b> [BİLİM] Ses su altında havadan hızlı yayılır." in out
    assert f"Biri yalan. Oyna: {ORIGIN}/" in out
    assert "Yarın 09.00'da açılır." in out

    # Sahte cevap alanları çıktıda asla görünmez
    assert "SIZMAMALI-GERCEK-METIN-123" not in out
    assert "SIZMAMALI-MAKUL-456" not in out
    assert "SIZMAMALI-ALINTI-789" not in out
    assert "is_lie" not in out


def test_format_revealed_set_contains_truth_source_stats_and_html_escape() -> None:
    payload = _sample_revealed_payload(with_stats=True)
    out = messages.format_revealed_set(payload, ORIGIN)

    assert "Dosya No. 41 · 18.12.2026" in out
    assert "<b>Yalan: Kart 3</b> [COĞRAFYA]" in out
    assert "Baykal &lt;en geniş&gt; &amp; en sığ göldür." in out
    assert "Baykal hacim bakımından &lt;en büyük&gt; &amp; en derin tatlı su gölüdür." in out
    assert (
        '<a href="https://en.wikipedia.org/w/index.php?title=Lake_Baikal&amp;oldid=1390521561">'
        "Lake &lt;Baikal&gt; &amp; Siberia</a> (rev. 1390521561)"
    ) in out
    assert "Oyuncuların %55'ini kandırdı · 120 oyuncu" in out
    assert f"{ORIGIN}/dosya/2026-12-18" in out


def test_format_revealed_set_without_stats() -> None:
    payload = _sample_revealed_payload(with_stats=False)
    out = messages.format_revealed_set(payload, ORIGIN)

    assert "<b>Yalan: Kart 3</b>" in out
    assert "kandırdı" not in out
    assert f"{ORIGIN}/dosya/2026-12-18" in out


def test_format_daily_broadcast_has_no_card_texts() -> None:
    revealed = _sample_revealed_payload()
    today = _sample_today_payload()

    out = messages.format_daily_broadcast(revealed, today, ORIGIN)
    assert out is not None
    assert "Dosya No. 41" in out
    assert "Kart 3" in out
    assert f"{ORIGIN}/dosya/2026-12-18" in out
    assert "Dosya No. 42" in out
    assert f"{ORIGIN}/" in out
    # Kart metinleri duyuruda yer almaz
    assert "Ahtapotların" not in out
    assert "Baykal" not in out


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("/bugun", "bugun"),
        ("/bugun@GununYalaniBot", "bugun"),
        ("/BUGUN", "bugun"),
        ("/BUGUN@GununYalaniBot   ekstra  arguman", "bugun"),
        ("  /dun   2026-12-18  ", "dun"),
        ("/YARDIM", "yardim"),
        ("/ABONELIK_IPTAL@BotAdi", "abonelik_iptal"),
        ("merhaba", None),
        ("", None),
        (None, None),
        ("/", None),
        ("/@GununYalaniBot", None),
    ],
)
def test_parse_command(raw: str | None, expected: str | None) -> None:
    assert messages.parse_command(raw) == expected


# --- store.py testleri ------------------------------------------------------


def test_store_subscribe_unsubscribe_and_reload(tmp_path: Path) -> None:
    state_file = tmp_path / "nested" / "bot-state.json"
    store = BotStore(state_file)
    assert store.chats == []
    assert store.offset == 0
    assert store.last_broadcast is None

    assert store.subscribe(101) is True
    assert store.subscribe(101) is False
    assert store.subscribe(202) is True
    store.set_offset(55)
    store.mark_broadcast("2026-12-19")

    reloaded = BotStore(state_file)
    assert reloaded.chats == [101, 202]
    assert reloaded.offset == 55
    assert reloaded.last_broadcast == "2026-12-19"

    assert reloaded.unsubscribe(101) is True
    assert reloaded.unsubscribe(101) is False
    assert BotStore(state_file).chats == [202]

    # Atomik yazma sonrası geçici dosya kalmaz
    tmp_leftovers = list(state_file.parent.glob("*.tmp"))
    assert tmp_leftovers == []


def test_store_corrupt_json_starts_with_empty_state(tmp_path: Path) -> None:
    state_file = tmp_path / "bot-state.json"
    state_file.write_text("{bozuk json", encoding="utf-8")

    store = BotStore(state_file)
    assert store.offset == 0
    assert store.chats == []
    assert store.last_broadcast is None

    # Dict olmayan geçerli JSON'da da güvenli başlar
    state_file.write_text("[1, 2, 3]", encoding="utf-8")
    store2 = BotStore(state_file)
    assert store2.offset == 0
    assert store2.chats == []


# --- Başlangıç doğrulaması (whoami 401/403 ve eksik ayar) -------------------


@pytest.mark.parametrize("status_code", [401, 403])
async def test_whoami_auth_failure_raises_meaningful_error(status_code: int) -> None:
    seen_headers: list[str | None] = []

    def handler(request: httpx.Request) -> httpx.Response:
        seen_headers.append(request.headers.get("X-API-Key"))
        assert request.url.path == "/api/v1/keys/whoami"
        return httpx.Response(status_code, json={"detail": "reddedildi"})

    transport = httpx.MockTransport(handler)
    async with ApiClient("http://api.test", "gy_live_test_secret", transport=transport) as api:
        with pytest.raises(ApiAuthError) as exc_info:
            await api.verify_key()

    assert seen_headers == ["gy_live_test_secret"]
    assert str(status_code) in str(exc_info.value)


async def test_whoami_success_and_missing_scope() -> None:
    def ok_handler(request: httpx.Request) -> httpx.Response:
        assert request.headers.get("X-API-Key") == "gy_live_ok"
        return httpx.Response(200, json={"scopes": ["read:public"]})

    async with ApiClient(
        "http://api.test", "gy_live_ok", transport=httpx.MockTransport(ok_handler)
    ) as api:
        assert await api.verify_key() == ["read:public"]

    def bad_scope_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={"scopes": ["other"]})

    async with ApiClient(
        "http://api.test", "gy_live_bad", transport=httpx.MockTransport(bad_scope_handler)
    ) as api:
        with pytest.raises(ApiAuthError):
            await api.verify_key()


async def test_run_exits_with_code_2_when_token_or_key_missing(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    cfg = _make_test_settings(tmp_path, telegram_public_bot_token=None, bot_api_key=None)
    code = await run(cfg)
    assert code == 2
    err = capsys.readouterr().err
    assert "TELEGRAM_PUBLIC_BOT_TOKEN" in err
    assert "BOT_API_KEY" in err


# --- Komut yönlendirme, polling, duyuru ve hata dayanıklılığı ---------------


async def test_commands_end_to_end_with_mock_transport(tmp_path: Path) -> None:
    today_payload = _sample_today_payload()
    revealed_payload = _sample_revealed_payload()
    sent_messages: list[dict[str, Any]] = []
    api_calls: list[tuple[str, str | None]] = []

    def api_handler(request: httpx.Request) -> httpx.Response:
        api_calls.append((str(request.url), request.headers.get("X-API-Key")))
        if request.url.path == "/api/v1/sets/today":
            return httpx.Response(200, json=today_payload)
        if request.url.path == "/api/v1/sets":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "number": 42,
                            "date": "2026-12-19",
                            "revealed": False,
                            "played": False,
                            "score": None,
                        },
                        {
                            "number": 41,
                            "date": "2026-12-18",
                            "revealed": True,
                            "played": False,
                            "score": None,
                        },
                    ],
                    "total": 2,
                },
            )
        if request.url.path == "/api/v1/sets/2026-12-18":
            return httpx.Response(200, json=revealed_payload)
        return httpx.Response(404, json={"detail": "yok"})

    updates = [
        {"update_id": 10, "message": {"chat": {"id": 1, "type": "private"}, "text": "/start"}},
        {"update_id": 11, "message": {"chat": {"id": 1, "type": "private"}, "text": "/bugun"}},
        {"update_id": 12, "message": {"chat": {"id": 1, "type": "private"}, "text": "/dun"}},
        {"update_id": 13, "message": {"chat": {"id": 1, "type": "private"}, "text": "/abone"}},
        {
            "update_id": 14,
            "message": {"chat": {"id": 1, "type": "private"}, "text": "/abonelik_iptal"},
        },
        {"update_id": 15, "message": {"chat": {"id": 1, "type": "private"}, "text": "selam"}},
        {
            "update_id": 16,
            "message": {"chat": {"id": -50, "type": "group"}, "text": "/bugun@GununYalaniBot"},
        },
        {
            "update_id": 17,
            "message": {"chat": {"id": -50, "type": "group"}, "text": "grupta sohbet"},
        },
    ]

    def tg_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        if request.url.path.endswith("/getUpdates"):
            return httpx.Response(200, json={"ok": True, "result": updates})
        if request.url.path.endswith("/sendMessage"):
            sent_messages.append(body)
            return httpx.Response(
                200, json={"ok": True, "result": {"message_id": len(sent_messages)}}
            )
        return httpx.Response(404)

    store = BotStore(tmp_path / "state.json")
    now = datetime(2026, 12, 19, 11, 0, tzinfo=ISTANBUL)

    async with (
        ApiClient(
            "http://api.test", "gy_live_key", transport=httpx.MockTransport(api_handler)
        ) as api,
        TelegramClient("123:SECRET_TOKEN", transport=httpx.MockTransport(tg_handler)) as tg,
    ):
        runner = BotRunner(api, tg, store, ORIGIN, tz=ISTANBUL, clock=lambda: now.astimezone(UTC))
        processed = await runner.poll_once()

    assert processed == 8
    assert store.offset == 18
    assert store.chats == []
    # Grup düz metnine cevap gönderilmez → 7 mesaj
    assert len(sent_messages) == 7
    assert all(
        m["parse_mode"] == "HTML" and m["disable_web_page_preview"] is True for m in sent_messages
    )
    assert "Günün Yalanı" in sent_messages[0]["text"]
    assert "Dosya No. 42" in sent_messages[1]["text"]
    assert "Yalan: Kart 3" in sent_messages[2]["text"]
    assert "abone oldun" in sent_messages[3]["text"]
    assert "iptal edildi" in sent_messages[4]["text"]
    assert "/yardim" in sent_messages[5]["text"]
    assert sent_messages[6]["chat_id"] == -50 and "Dosya No. 42" in sent_messages[6]["text"]
    assert all(key == "gy_live_key" for _, key in api_calls)


async def test_daily_broadcast_schedule_idempotency_and_403_cleanup(tmp_path: Path) -> None:
    today_payload = _sample_today_payload()
    revealed_payload = _sample_revealed_payload()
    delivered: list[tuple[int, str]] = []

    def api_handler(request: httpx.Request) -> httpx.Response:
        if request.url.path == "/api/v1/sets/today":
            return httpx.Response(200, json=today_payload)
        if request.url.path == "/api/v1/sets":
            return httpx.Response(
                200,
                json={
                    "items": [
                        {
                            "number": 42,
                            "date": "2026-12-19",
                            "revealed": False,
                            "played": False,
                            "score": None,
                        },
                        {
                            "number": 41,
                            "date": "2026-12-18",
                            "revealed": True,
                            "played": False,
                            "score": None,
                        },
                    ],
                    "total": 2,
                },
            )
        if request.url.path == "/api/v1/sets/2026-12-18":
            return httpx.Response(200, json=revealed_payload)
        return httpx.Response(404)

    def tg_handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        chat_id = body["chat_id"]
        if chat_id == 202:
            return httpx.Response(
                403,
                json={"ok": False, "error_code": 403, "description": "Forbidden: bot was blocked"},
            )
        delivered.append((chat_id, body["text"]))
        return httpx.Response(200, json={"ok": True, "result": {"message_id": 1}})

    store = BotStore(tmp_path / "state.json")
    store.subscribe(101)
    store.subscribe(202)
    store.subscribe(303)

    current_time = datetime(2026, 12, 19, 9, 1, tzinfo=ISTANBUL)

    async with (
        ApiClient(
            "http://api.test", "gy_live_key", transport=httpx.MockTransport(api_handler)
        ) as api,
        TelegramClient("123:SECRET_TOKEN", transport=httpx.MockTransport(tg_handler)) as tg,
    ):
        runner = BotRunner(
            api, tg, store, ORIGIN, tz=ISTANBUL, clock=lambda: current_time.astimezone(UTC)
        )

        # 09.01 → gönderilmez
        assert await runner.maybe_broadcast() == 0
        assert delivered == []
        assert store.last_broadcast is None

        # 09.02 → bir kez gönderilir; 202 (403) listeden düşer
        current_time = datetime(2026, 12, 19, 9, 2, tzinfo=ISTANBUL)
        sent = await runner.maybe_broadcast()
        assert sent == 2
        assert [cid for cid, _ in delivered] == [101, 303]
        assert store.chats == [101, 303]
        assert store.last_broadcast == "2026-12-19"
        # Duyuruda kart metni yok, yalnızca özet ve linkler var
        assert "Ahtapotların" not in delivered[0][1]
        assert f"{ORIGIN}/dosya/2026-12-18" in delivered[0][1]
        assert f"{ORIGIN}/" in delivered[0][1]

        # Aynı gün tekrar gönderilmez
        current_time = datetime(2026, 12, 19, 9, 30, tzinfo=ISTANBUL)
        assert await runner.maybe_broadcast() == 0
        assert len(delivered) == 2

        # Ertesi gün bot geç başlarsa (12.00 sonrası) bayat duyuru gitmez
        current_time = datetime(2026, 12, 20, 12, 0, tzinfo=ISTANBUL)
        assert await runner.maybe_broadcast() == 0
        assert store.last_broadcast == "2026-12-19"

        # Ertesi gün 09.02 → tekrar gönderilir
        current_time = datetime(2026, 12, 20, 9, 2, tzinfo=ISTANBUL)
        assert await runner.maybe_broadcast() == 2
        assert store.last_broadcast == "2026-12-20"


async def test_rate_limit_retry_after_and_exponential_backoff(tmp_path: Path) -> None:
    sleeps: list[float] = []
    stop = asyncio.Event()
    calls = 0

    def tg_handler(_request: httpx.Request) -> httpx.Response:
        nonlocal calls
        calls += 1
        if calls == 1:
            return httpx.Response(
                429,
                json={"ok": False, "error_code": 429, "parameters": {"retry_after": 17}},
            )
        if calls in (2, 3, 4):
            return httpx.Response(502, json={"ok": False, "description": "Bad Gateway"})
        stop.set()
        return httpx.Response(200, json={"ok": True, "result": []})

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    store = BotStore(tmp_path / "state.json")
    now = datetime(2026, 12, 19, 8, 0, tzinfo=ISTANBUL)

    async with (
        ApiClient(
            "http://api.test", "k", transport=httpx.MockTransport(lambda _r: httpx.Response(404))
        ) as api,
        TelegramClient("123:SECRET_TOKEN", transport=httpx.MockTransport(tg_handler)) as tg,
    ):
        runner = BotRunner(
            api,
            tg,
            store,
            ORIGIN,
            tz=ISTANBUL,
            clock=lambda: now.astimezone(UTC),
            sleep=fake_sleep,
        )
        await runner.run_forever(stop)

    assert sleeps == [17.0, 1.0, 2.0, 4.0]


async def test_telegram_error_never_leaks_token() -> None:
    secret_token = "999999:SUPER_SECRET_BOT_TOKEN_XYZ"

    def fail_handler(request: httpx.Request) -> httpx.Response:
        raise httpx.ConnectError(f"failed to reach {request.url}")

    async with TelegramClient(secret_token, transport=httpx.MockTransport(fail_handler)) as tg:
        assert secret_token not in repr(tg)
        with pytest.raises(TelegramError) as exc_info:
            await tg.get_updates()

    assert secret_token not in str(exc_info.value)

    def rate_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            429,
            json={"ok": False, "error_code": 429, "parameters": {"retry_after": 12}},
        )

    async with TelegramClient(secret_token, transport=httpx.MockTransport(rate_handler)) as tg:
        with pytest.raises(TelegramRateLimitError) as rl_exc:
            await tg.send_message(1, "test")
        assert rl_exc.value.retry_after == 12.0
        assert secret_token not in str(rl_exc.value)
