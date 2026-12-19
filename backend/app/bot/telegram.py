"""İnce Telegram Bot API istemcisi (`httpx` ile long polling ve `sendMessage`).

Güvenlik: Bot token'ı ve tam istek URL'leri hiçbir zaman hata mesajlarına ya da
loglara yazılmaz.
"""

from __future__ import annotations

from types import TracebackType
from typing import Any

import httpx


class TelegramError(Exception):
    """Telegram API çağrısında genel hata (token/URL içermez)."""

    def __init__(
        self,
        message: str,
        *,
        status_code: int | None = None,
        description: str = "",
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.description = description


class TelegramRateLimitError(TelegramError):
    """Telegram 429 Too Many Requests yanıtı."""

    def __init__(
        self,
        retry_after: float,
        *,
        description: str = "Too Many Requests",
    ) -> None:
        super().__init__(
            f"Telegram hız sınırı (429), retry_after={retry_after}s",
            status_code=429,
            description=description,
        )
        self.retry_after = max(1.0, float(retry_after))


class TelegramForbiddenError(TelegramError):
    """Telegram 403 Forbidden (bot kullanıcı tarafından engellenmiş ya da gruptan atılmış)."""

    def __init__(self, description: str = "Forbidden") -> None:
        super().__init__(
            f"Telegram erişim reddi (403): {description}",
            status_code=403,
            description=description,
        )


def _extract_retry_after(body: dict[str, Any]) -> float:
    params = body.get("parameters")
    if isinstance(params, dict):
        raw = params.get("retry_after")
        if isinstance(raw, (int, float)) and not isinstance(raw, bool):
            return max(1.0, float(raw))
    return 5.0


class TelegramClient:
    """`httpx.AsyncClient` tabanlı ince Telegram Bot API istemcisi."""

    def __init__(
        self,
        token: str,
        *,
        api_base: str = "https://api.telegram.org",
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = 40.0,
    ) -> None:
        self._base_path = f"/bot{token}"
        self._client = httpx.AsyncClient(
            base_url=api_base.rstrip("/"),
            timeout=timeout,
            transport=transport,
        )

    def __repr__(self) -> str:
        return "TelegramClient(<redacted>)"

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> TelegramClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def _post(
        self,
        method: str,
        payload: dict[str, Any],
        *,
        request_timeout: float | None = None,
    ) -> Any:
        try:
            resp = await self._client.post(
                f"{self._base_path}/{method}",
                json=payload,
                timeout=request_timeout,
            )
        except httpx.HTTPError as exc:
            # httpx hata metni URL (dolayısıyla token) içerebilir; yalnızca sınıf adını aktar.
            raise TelegramError(f"Telegram ağ hatası ({method}): {type(exc).__name__}") from None

        body: dict[str, Any] = {}
        try:
            parsed = resp.json()
            if isinstance(parsed, dict):
                body = parsed
        except ValueError:
            body = {}

        description = str(body.get("description") or "")
        error_code = body.get("error_code")
        code = error_code if isinstance(error_code, int) else resp.status_code

        if code == 429 or resp.status_code == 429:
            raise TelegramRateLimitError(
                _extract_retry_after(body),
                description=description or "Too Many Requests",
            )
        if code == 403 or resp.status_code == 403:
            raise TelegramForbiddenError(description=description or "Forbidden")
        if resp.status_code >= 400 or body.get("ok") is False:
            raise TelegramError(
                f"Telegram API hatası ({method}, HTTP {code}): {description or 'bilinmeyen hata'}",
                status_code=code,
                description=description,
            )

        return body.get("result")

    async def get_updates(
        self,
        offset: int | None = None,
        *,
        poll_timeout: int = 30,
        allowed_updates: list[str] | None = None,
    ) -> list[dict[str, Any]]:
        payload: dict[str, Any] = {
            "timeout": poll_timeout,
            "allowed_updates": allowed_updates if allowed_updates is not None else ["message"],
        }
        if offset is not None:
            payload["offset"] = offset
        result = await self._post("getUpdates", payload, request_timeout=float(poll_timeout) + 10.0)
        if not isinstance(result, list):
            return []
        return [u for u in result if isinstance(u, dict)]

    async def send_message(
        self,
        chat_id: int,
        html_text: str,
        *,
        disable_web_page_preview: bool = True,
    ) -> dict[str, Any]:
        payload: dict[str, Any] = {
            "chat_id": chat_id,
            "text": html_text,
            "parse_mode": "HTML",
            "disable_web_page_preview": disable_web_page_preview,
        }
        result = await self._post("sendMessage", payload, request_timeout=15.0)
        return result if isinstance(result, dict) else {}
