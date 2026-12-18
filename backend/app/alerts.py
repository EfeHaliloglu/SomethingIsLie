"""Admin uyarıları: her zaman loga yazılır, Telegram ayarlıysa oraya da gönderilir."""

import logging

import httpx

from app.config import Settings

log = logging.getLogger("gy.alerts")


async def send_alert(settings: Settings, text: str) -> None:
    log.warning("UYARI: %s", text)
    if not (settings.telegram_bot_token and settings.telegram_chat_id):
        return
    url = f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage"
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            await client.post(url, json={"chat_id": settings.telegram_chat_id, "text": text})
    except httpx.HTTPError:
        log.exception("Telegram uyarısı gönderilemedi")
