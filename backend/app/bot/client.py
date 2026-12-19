"""Günün Yalanı herkese açık API okuyucusu.

Mimari ilke: Veritabanına bağlanmaz, uygulama modellerini import etmez.
Yalnızca `read:public` kapsamlı `X-API-Key` başlığıyla şu uçları okur:
- `GET /api/v1/keys/whoami`
- `GET /api/v1/sets/today`
- `GET /api/v1/sets/{date}`
- `GET /api/v1/sets?limit=2`
"""

from __future__ import annotations

from types import TracebackType
from typing import Any

import httpx

SCOPE_READ_PUBLIC = "read:public"


class ApiError(Exception):
    """API çağrısında beklenmeyen ağ veya HTTP hatası."""

    def __init__(self, message: str, *, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


class ApiAuthError(ApiError):
    """API anahtarı geçersiz (401) veya `read:public` kapsamı yok (403)."""


class ApiClient:
    """Yalnızca herkese açık set uçlarını ve anahtar doğrulamasını okuyan HTTP istemcisi."""

    def __init__(
        self,
        base_url: str,
        api_key: str,
        *,
        transport: httpx.AsyncBaseTransport | None = None,
        timeout: float = 15.0,
    ) -> None:
        self._base_url = base_url.rstrip("/")
        self._client = httpx.AsyncClient(
            base_url=self._base_url,
            headers={"X-API-Key": api_key, "Accept": "application/json"},
            timeout=timeout,
            transport=transport,
        )

    async def aclose(self) -> None:
        await self._client.aclose()

    async def __aenter__(self) -> ApiClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def _get(self, path: str, *, params: dict[str, Any] | None = None) -> httpx.Response:
        try:
            return await self._client.get(path, params=params)
        except httpx.HTTPError as exc:
            raise ApiError(f"API isteği başarısız ({path}): {type(exc).__name__}") from None

    @staticmethod
    def _parse_json_dict(resp: httpx.Response, path: str) -> dict[str, Any]:
        try:
            data = resp.json()
        except ValueError:
            raise ApiError(
                f"API geçersiz JSON döndürdü ({path})", status_code=resp.status_code
            ) from None
        if not isinstance(data, dict):
            raise ApiError(
                f"API beklenmeyen yanıt biçimi döndürdü ({path})", status_code=resp.status_code
            )
        return data

    async def verify_key(self) -> list[str]:
        """Başlangıçta `GET /api/v1/keys/whoami` ile `read:public` anahtarını doğrular."""
        path = "/api/v1/keys/whoami"
        resp = await self._get(path)
        if resp.status_code == 401:
            raise ApiAuthError(
                "BOT_API_KEY geçersiz veya iptal edilmiş (HTTP 401).", status_code=401
            )
        if resp.status_code == 403:
            raise ApiAuthError(
                "BOT_API_KEY read:public yetkisine sahip değil (HTTP 403).", status_code=403
            )
        if resp.status_code >= 400:
            raise ApiError(
                f"API anahtarı doğrulanamadı (HTTP {resp.status_code}).",
                status_code=resp.status_code,
            )

        data = self._parse_json_dict(resp, path)
        raw_scopes = data.get("scopes")
        if not isinstance(raw_scopes, list):
            raise ApiError("whoami yanıtında scopes alanı eksik.", status_code=resp.status_code)
        scopes = [str(s) for s in raw_scopes]
        if SCOPE_READ_PUBLIC not in scopes:
            raise ApiAuthError("BOT_API_KEY read:public kapsamını içermiyor.", status_code=403)
        return scopes

    async def get_today_set(self) -> dict[str, Any] | None:
        """`GET /api/v1/sets/today` — bugün için set yoksa None döner."""
        path = "/api/v1/sets/today"
        resp = await self._get(path)
        if resp.status_code == 404:
            return None
        if resp.status_code >= 400:
            raise ApiError(
                f"Bugünün dosyası okunamadı (HTTP {resp.status_code}).",
                status_code=resp.status_code,
            )
        return self._parse_json_dict(resp, path)

    async def get_set_by_date(self, date_iso: str) -> dict[str, Any] | None:
        """`GET /api/v1/sets/{date}` — kayıt yoksa None döner."""
        path = f"/api/v1/sets/{date_iso}"
        resp = await self._get(path)
        if resp.status_code == 404:
            return None
        if resp.status_code >= 400:
            raise ApiError(
                f"Dosya okunamadı ({date_iso}, HTTP {resp.status_code}).",
                status_code=resp.status_code,
            )
        return self._parse_json_dict(resp, path)

    async def list_recent_sets(self, limit: int = 2) -> list[dict[str, Any]]:
        """`GET /api/v1/sets?limit=2` — en güncel set özetlerini döner."""
        path = "/api/v1/sets"
        resp = await self._get(path, params={"limit": limit})
        if resp.status_code >= 400:
            raise ApiError(
                f"Arşiv listesi okunamadı (HTTP {resp.status_code}).",
                status_code=resp.status_code,
            )
        data = self._parse_json_dict(resp, path)
        items = data.get("items")
        if not isinstance(items, list):
            return []
        return [item for item in items if isinstance(item, dict)]

    async def get_latest_revealed_set(self) -> dict[str, Any] | None:
        """En son açılmış dosyayı `GET /api/v1/sets?limit=2` ve `/sets/{date}` ile okur."""
        items = await self.list_recent_sets(limit=2)
        for item in items:
            if item.get("revealed") is True and isinstance(item.get("date"), str):
                detail = await self.get_set_by_date(item["date"])
                if detail is not None and detail.get("revealed") is True:
                    return detail
        return None
