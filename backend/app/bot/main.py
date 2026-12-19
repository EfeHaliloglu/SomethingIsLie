"""Telegram botu ana döngüsü, komut yönlendirme ve 09.02 günlük duyuru zamanlayıcısı.

Çalıştırma: `python -m app.bot`.
Mimari ilke: Bu modül veritabanına bağlanmaz ve uygulama modellerini import etmez;
yalnızca `ApiClient` üzerinden herkese açık HTTP uçlarını okur.
"""

from __future__ import annotations

import asyncio
import logging
import signal
import sys
from collections.abc import Awaitable, Callable, Mapping
from datetime import UTC, datetime, time
from typing import Any
from zoneinfo import ZoneInfo

from app.bot import messages
from app.bot.client import ApiAuthError, ApiClient, ApiError
from app.bot.store import BotStore
from app.bot.telegram import (
    TelegramClient,
    TelegramError,
    TelegramForbiddenError,
    TelegramRateLimitError,
)
from app.config import Settings, get_settings

log = logging.getLogger("gy.bot")

BROADCAST_TIME = time(9, 2)
# Bot gün içinde geç başlarsa (ör. akşam) eski duyuruyu atmasın.
BROADCAST_DEADLINE = time(12, 0)
DEFAULT_POLL_TIMEOUT = 30
MAX_BACKOFF_SECONDS = 60.0

Clock = Callable[[], datetime]
Sleeper = Callable[[float], Awaitable[None]]


def _default_clock() -> datetime:
    return datetime.now(UTC)


class BotRunner:
    """Polling döngüsü, komut işleme ve 09.02 günlük duyuruyu yönetir."""

    def __init__(
        self,
        api: ApiClient,
        telegram: TelegramClient,
        store: BotStore,
        public_origin: str,
        *,
        tz: ZoneInfo | None = None,
        clock: Clock = _default_clock,
        sleep: Sleeper = asyncio.sleep,
        poll_timeout: int = DEFAULT_POLL_TIMEOUT,
    ) -> None:
        self._api = api
        self._telegram = telegram
        self._store = store
        self._public_origin = public_origin.rstrip("/")
        self._tz = tz or ZoneInfo("Europe/Istanbul")
        self._clock = clock
        self._sleep = sleep
        self._poll_timeout = poll_timeout

    async def _send_safe(self, chat_id: int, html_text: str) -> bool:
        """Mesaj gönderir; 403'te abonelikten düşürür, 429'da bir kez yeniden dener."""
        for attempt in range(2):
            try:
                await self._telegram.send_message(chat_id, html_text)
                return True
            except TelegramForbiddenError:
                removed = self._store.unsubscribe(chat_id)
                log.info(
                    "Sohbet botu engelledi (403); abonelikten düşürüldü=%s (chat_id=%s)",
                    removed,
                    chat_id,
                )
                return False
            except TelegramRateLimitError as exc:
                if attempt == 0:
                    log.warning(
                        "Telegram 429 (chat_id=%s), %ss bekleniyor", chat_id, exc.retry_after
                    )
                    await self._sleep(exc.retry_after)
                    continue
                log.warning("Telegram 429 yeniden denemede de sürdü (chat_id=%s)", chat_id)
                return False
            except TelegramError as exc:
                log.warning("Telegram mesajı gönderilemedi (chat_id=%s): %s", chat_id, exc)
                return False
        return False

    async def handle_update(self, update: Mapping[str, Any]) -> None:
        """Tek bir Telegram güncellemesini işler."""
        message = update.get("message")
        if not isinstance(message, Mapping):
            return
        chat = message.get("chat")
        if not isinstance(chat, Mapping):
            return
        chat_id = chat.get("id")
        if not isinstance(chat_id, int) or isinstance(chat_id, bool):
            return
        text = message.get("text")
        if not isinstance(text, str):
            return

        chat_type = str(chat.get("type") or "private")
        cmd = messages.parse_command(text)

        if cmd is None:
            if chat_type in ("group", "supergroup"):
                return
            await self._send_safe(chat_id, messages.format_unknown_command())
            return

        if cmd in ("start", "yardim"):
            reply = messages.format_help(self._public_origin)
        elif cmd == "bugun":
            try:
                today = await self._api.get_today_set()
            except ApiError as exc:
                log.warning("/bugun API hatası: %s", exc)
                reply = messages.format_api_error()
            else:
                if today is None:
                    reply = messages.format_no_today_set(self._public_origin)
                else:
                    reply = messages.format_today_set(today, self._public_origin, now=self._clock())
        elif cmd == "dun":
            try:
                revealed = await self._api.get_latest_revealed_set()
            except ApiError as exc:
                log.warning("/dun API hatası: %s", exc)
                reply = messages.format_api_error()
            else:
                if revealed is None:
                    reply = messages.format_no_revealed_set(self._public_origin)
                else:
                    reply = messages.format_revealed_set(revealed, self._public_origin)
        elif cmd == "abone":
            added = self._store.subscribe(chat_id)
            reply = messages.format_subscribed(already=not added)
        elif cmd == "abonelik_iptal":
            removed = self._store.unsubscribe(chat_id)
            reply = messages.format_unsubscribed(removed=removed)
        else:
            if chat_type in ("group", "supergroup"):
                return
            reply = messages.format_unknown_command()

        await self._send_safe(chat_id, reply)

    async def poll_once(self) -> int:
        """Bir `getUpdates` turu çalıştırır, işlenen güncelleme sayısını döner."""
        offset = self._store.offset if self._store.offset > 0 else None
        updates = await self._telegram.get_updates(offset=offset, poll_timeout=self._poll_timeout)
        processed = 0
        for update in updates:
            update_id = update.get("update_id")
            try:
                await self.handle_update(update)
            finally:
                if isinstance(update_id, int) and not isinstance(update_id, bool):
                    self._store.set_offset(update_id + 1)
            processed += 1
        return processed

    async def maybe_broadcast(self) -> int:
        """İstanbul saati 09.02 ve sonrasıysa, gün içinde tek seferlik duyuruyu gönderir.

        Başarıyla gönderilen sohbet sayısını döner.
        """
        local_now = self._clock().astimezone(self._tz)
        if not (BROADCAST_TIME <= local_now.time() < BROADCAST_DEADLINE):
            return 0

        today_iso = local_now.date().isoformat()
        if self._store.last_broadcast == today_iso:
            return 0

        chats = self._store.chats
        if not chats:
            return 0

        try:
            revealed_set = await self._api.get_latest_revealed_set()
            today_set = await self._api.get_today_set()
        except ApiError as exc:
            log.warning("Günlük duyuru için API okunamadı: %s", exc)
            return 0

        text = messages.format_daily_broadcast(revealed_set, today_set, self._public_origin)
        if text is None:
            return 0

        sent = 0
        for chat_id in chats:
            if await self._send_safe(chat_id, text):
                sent += 1

        self._store.mark_broadcast(today_iso)
        log.info(
            "Günlük duyuru tamamlandı (%s): %d/%d sohbete gönderildi",
            today_iso,
            sent,
            len(chats),
        )
        return sent

    async def run_forever(self, stop_event: asyncio.Event) -> None:
        """Üstel geri çekilme (≤60 sn) ve 429 `retry_after` uyumuyla sürekli çalışır."""
        backoff = 1.0
        while not stop_event.is_set():
            try:
                await self.maybe_broadcast()
                await self.poll_once()
                backoff = 1.0
            except TelegramRateLimitError as exc:
                log.warning("Telegram 429 hız sınırı, %ss bekleniyor", exc.retry_after)
                await self._sleep(exc.retry_after)
            except (TelegramError, ApiError) as exc:
                log.warning("Bot döngüsü hatası (%s), %.1fs sonra yeniden denenecek", exc, backoff)
                await self._sleep(backoff)
                backoff = min(backoff * 2.0, MAX_BACKOFF_SECONDS)
            except asyncio.CancelledError:
                raise
            except Exception:
                log.exception(
                    "Beklenmeyen bot döngüsü hatası, %.1fs sonra yeniden denenecek", backoff
                )
                await self._sleep(backoff)
                backoff = min(backoff * 2.0, MAX_BACKOFF_SECONDS)


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s %(message)s",
    )
    # httpx/httpcore INFO logları Telegram bot token'ını içeren URL'leri yazdırabilir.
    logging.getLogger("httpx").setLevel(logging.WARNING)
    logging.getLogger("httpcore").setLevel(logging.WARNING)


async def run(settings: Settings | None = None) -> int:
    """Botu doğrular ve durdurma sinyaline kadar çalıştırır; çıkış kodu döner."""
    _configure_logging()
    cfg = settings if settings is not None else get_settings()

    token = (cfg.telegram_public_bot_token or "").strip()
    api_key = (cfg.bot_api_key or "").strip()
    missing: list[str] = []
    if not token:
        missing.append("TELEGRAM_PUBLIC_BOT_TOKEN")
    if not api_key:
        missing.append("BOT_API_KEY")
    if missing:
        print(
            f"Hata: Eksik bot ayarları: {', '.join(missing)}. "
            "Botu başlatmak için her iki değişken de .env içinde tanımlı olmalıdır.",
            file=sys.stderr,
        )
        return 2

    tz = ZoneInfo(cfg.timezone)
    store = BotStore(cfg.bot_state_path)

    async with (
        ApiClient(cfg.bot_api_base, api_key) as api,
        TelegramClient(token) as telegram,
    ):
        try:
            scopes = await api.verify_key()
        except ApiAuthError as exc:
            log.error("API anahtarı doğrulaması başarısız: %s", exc)
            print(f"Hata: {exc}", file=sys.stderr)
            return 2
        except ApiError as exc:
            log.error("API başlangıç bağlantısı başarısız: %s", exc)
            print(f"Hata: {exc}", file=sys.stderr)
            return 1

        log.info("Telegram botu başlatıldı (kapsamlar=%s, abone=%d)", scopes, len(store.chats))
        stop = asyncio.Event()
        loop = asyncio.get_running_loop()
        for sig in (signal.SIGINT, signal.SIGTERM):
            try:
                loop.add_signal_handler(sig, stop.set)
            except NotImplementedError:  # Windows
                pass

        runner = BotRunner(
            api=api,
            telegram=telegram,
            store=store,
            public_origin=cfg.public_origin,
            tz=tz,
        )
        await runner.run_forever(stop)
    return 0


def cli_main() -> int:
    try:
        return asyncio.run(run())
    except KeyboardInterrupt:
        return 0
