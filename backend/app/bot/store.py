"""Bot durum deposu: Telegram offset, abone sohbetler ve son duyuru tarihi.

Durum tek bir JSON dosyasında tutulur ve atomik yazma (geçici dosya + `os.replace`)
ile güncellenir. Bozuk ya da okunamayan dosyada boş durumla güvenli biçimde başlar.
"""

from __future__ import annotations

import contextlib
import json
import logging
import os
import tempfile
from datetime import date
from pathlib import Path

log = logging.getLogger("gy.bot.store")


class BotStore:
    """Botun kalıcı çalışma durumunu JSON dosyasında yönetir."""

    def __init__(self, path: str | Path) -> None:
        self.path = Path(path)
        self._offset: int = 0
        self._chats: set[int] = set()
        self._last_broadcast: str | None = None
        self.load()

    def load(self) -> None:
        """Diskten durumu yükler; dosya yoksa ya da bozuksa boş durumla başlar."""
        self._offset = 0
        self._chats = set()
        self._last_broadcast = None

        if not self.path.exists():
            return
        try:
            raw = self.path.read_text(encoding="utf-8")
            data = json.loads(raw)
        except (OSError, json.JSONDecodeError, ValueError):
            log.warning("Bot durum dosyası okunamadı (%s); boş durumla başlanıyor", self.path)
            return

        if not isinstance(data, dict):
            log.warning(
                "Bot durum dosyası geçersiz biçimde (%s); boş durumla başlanıyor", self.path
            )
            return

        offset = data.get("offset", 0)
        if isinstance(offset, int) and not isinstance(offset, bool) and offset >= 0:
            self._offset = offset

        chats = data.get("chats", [])
        if isinstance(chats, list):
            self._chats = {c for c in chats if isinstance(c, int) and not isinstance(c, bool)}

        last_broadcast = data.get("last_broadcast")
        if isinstance(last_broadcast, str) and last_broadcast.strip():
            self._last_broadcast = last_broadcast.strip()

    def save(self) -> None:
        """Durumu geçici dosyaya yazıp `os.replace` ile atomik olarak kaydeder."""
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "offset": self._offset,
            "chats": sorted(self._chats),
            "last_broadcast": self._last_broadcast,
        }
        serialized = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"

        tmp_path: str | None = None
        try:
            with tempfile.NamedTemporaryFile(
                mode="w",
                encoding="utf-8",
                dir=self.path.parent,
                prefix=f".{self.path.name}.",
                suffix=".tmp",
                delete=False,
            ) as tmp:
                tmp_path = tmp.name
                tmp.write(serialized)
                tmp.flush()
                os.fsync(tmp.fileno())
            os.replace(tmp_path, self.path)
            tmp_path = None
        finally:
            if tmp_path is not None:
                with contextlib.suppress(OSError):
                    os.unlink(tmp_path)

    @property
    def offset(self) -> int:
        return self._offset

    def set_offset(self, offset: int) -> None:
        if offset < 0 or offset == self._offset:
            return
        self._offset = offset
        self.save()

    @property
    def chats(self) -> list[int]:
        return sorted(self._chats)

    def is_subscribed(self, chat_id: int) -> bool:
        return chat_id in self._chats

    def subscribe(self, chat_id: int) -> bool:
        """Sohbeti kaydeder. Yeni eklendiyse True, zaten aboneyse False döner."""
        if chat_id in self._chats:
            return False
        self._chats.add(chat_id)
        self.save()
        return True

    def unsubscribe(self, chat_id: int) -> bool:
        """Sohbeti çıkarır. Çıkarıldıysa True, zaten kayıtlı değilse False döner."""
        if chat_id not in self._chats:
            return False
        self._chats.remove(chat_id)
        self.save()
        return True

    @property
    def last_broadcast(self) -> str | None:
        return self._last_broadcast

    def mark_broadcast(self, day: str | date) -> None:
        day_str = day.isoformat() if isinstance(day, date) else day
        if self._last_broadcast == day_str:
            return
        self._last_broadcast = day_str
        self.save()
