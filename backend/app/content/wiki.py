"""MediaWiki API istemcisi: Vikipedi maddelerini revizyon kimliğiyle çeker."""

from __future__ import annotations

import asyncio
import math
import re
import time
from dataclasses import dataclass
from datetime import UTC, datetime
from email.utils import parsedate_to_datetime
from types import TracebackType
from urllib.parse import urlencode

import httpx

USER_AGENT = "gunun-yalani/0.1 (educational trivia game)"
_BACKOFF_SECONDS: tuple[float, ...] = (5.0, 10.0, 20.0)
_RETRY_STATUSES = frozenset({429, 503})
_MAX_RETRY_DELAY = 60.0
_LANG_RE = re.compile(r"^[a-zA-Z0-9-]{2,16}$")
_HEADING_RE = re.compile(r"^={2,}\s*(.+?)\s*={2,}\s*$")
_CUTOFF_SECTIONS = frozenset(
    s.casefold()
    for s in (
        "See also",
        "References",
        "Notes",
        "Explanatory notes",
        "Citations",
        "Further reading",
        "External links",
        "Bibliography",
        "Sources",
        "Ayrıca bakınız",
        "Kaynakça",
        "Notlar",
        "Dipnotlar",
        "İleri okuma",
        "ileri okuma",
        "Dış bağlantılar",
        "Bibliyografya",
    )
)


class WikiError(Exception):
    """MediaWiki API isteği veya yanıtı başarısız oldu."""


@dataclass(frozen=True)
class Article:
    lang: str
    title: str
    oldid: int
    url: str
    text: str


def strip_trailing_sections(text: str) -> str:
    """Kaynakça / ayrıca bakınız benzeri son bölümleri ve sonrasını metinden atar."""
    lines = text.splitlines()
    for idx, line in enumerate(lines):
        match = _HEADING_RE.match(line)
        if match and match.group(1).strip().casefold() in _CUTOFF_SECTIONS:
            return "\n".join(lines[:idx]).strip()
    return text.strip()


def _parse_retry_after(header_value: str | None, default: float) -> float:
    if header_value is None:
        return default
    raw = header_value.strip()
    try:
        seconds = float(raw)
    except ValueError:
        try:
            dt = parsedate_to_datetime(raw)
        except (TypeError, ValueError):
            return default
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=UTC)
        return max(0.0, (dt - datetime.now(UTC)).total_seconds())
    if math.isfinite(seconds) and seconds >= 0:
        return seconds
    return default


class WikiClient:
    """Hız sınırlı, yeniden denemeli async MediaWiki istemcisi."""

    def __init__(
        self,
        http: httpx.AsyncClient | None = None,
        *,
        min_interval: float = 1.0,
    ) -> None:
        if min_interval < 0:
            raise ValueError("min_interval negatif olamaz")
        self._owns_http = http is None
        self._http = (
            http
            if http is not None
            else httpx.AsyncClient(headers={"User-Agent": USER_AGENT}, timeout=30.0)
        )
        self._min_interval = min_interval
        self._lock = asyncio.Lock()
        self._last_request: float | None = None

    async def __aenter__(self) -> WikiClient:
        return self

    async def __aexit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        await self.aclose()

    async def aclose(self) -> None:
        if self._owns_http:
            await self._http.aclose()

    async def _wait_turn(self) -> None:
        async with self._lock:
            if self._last_request is not None and self._min_interval > 0:
                remaining = self._min_interval - (time.monotonic() - self._last_request)
                if remaining > 0:
                    await asyncio.sleep(remaining)
            self._last_request = time.monotonic()

    async def fetch(self, title: str, lang: str = "en") -> Article | None:
        if not _LANG_RE.fullmatch(lang):
            raise WikiError(f"Geçersiz Vikipedi dil kodu: {lang!r}")

        api_url = f"https://{lang}.wikipedia.org/w/api.php"
        params = {
            "action": "query",
            "prop": "extracts|revisions|pageprops",
            "explaintext": "1",
            "rvprop": "ids",
            "redirects": "1",
            "format": "json",
            "formatversion": "2",
            "titles": title,
        }

        response: httpx.Response | None = None
        for attempt in range(len(_BACKOFF_SECONDS) + 1):
            await self._wait_turn()
            try:
                response = await self._http.get(
                    api_url, params=params, headers={"User-Agent": USER_AGENT}
                )
            except httpx.HTTPError as exc:
                raise WikiError(f"MediaWiki ağ hatası: {exc}") from exc

            if response.status_code in _RETRY_STATUSES:
                if attempt < len(_BACKOFF_SECONDS):
                    delay = min(
                        _MAX_RETRY_DELAY,
                        _parse_retry_after(
                            response.headers.get("Retry-After"), _BACKOFF_SECONDS[attempt]
                        ),
                    )
                    await asyncio.sleep(delay)
                    continue
                raise WikiError(f"MediaWiki HTTP {response.status_code}: yeniden denemeler tükendi")
            break

        assert response is not None
        if response.status_code != 200:
            raise WikiError(f"MediaWiki beklenmeyen HTTP {response.status_code}")

        try:
            payload = response.json()
        except ValueError as exc:
            raise WikiError("MediaWiki yanıtı geçerli JSON değil") from exc

        if not isinstance(payload, dict):
            raise WikiError("MediaWiki yanıt biçimi geçersiz")

        query = payload.get("query")
        pages = query.get("pages") if isinstance(query, dict) else None
        if not isinstance(pages, list) or not pages:
            return None

        page = pages[0]
        if not isinstance(page, dict):
            raise WikiError("MediaWiki sayfa verisi geçersiz")

        if page.get("missing") or page.get("invalid"):
            return None

        pageprops = page.get("pageprops")
        if isinstance(pageprops, dict) and "disambiguation" in pageprops:
            return None

        revisions = page.get("revisions")
        if not isinstance(revisions, list) or not revisions or not isinstance(revisions[0], dict):
            raise WikiError("MediaWiki yanıtında revizyon bilgisi yok")
        revid = revisions[0].get("revid")
        if revid is None:
            raise WikiError("MediaWiki yanıtında revid bulunamadı")
        oldid = int(revid)

        resolved_title = str(page.get("title") or title)
        raw_text = str(page.get("extract") or "")
        cleaned_text = strip_trailing_sections(raw_text)
        url = (
            f"https://{lang}.wikipedia.org/w/index.php?"
            f"{urlencode({'title': resolved_title, 'oldid': oldid})}"
        )
        return Article(lang=lang, title=resolved_title, oldid=oldid, url=url, text=cleaned_text)
