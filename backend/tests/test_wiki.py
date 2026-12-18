"""MediaWiki istemcisi birim testleri (tamamen httpx.MockTransport ile, ağsız)."""

from urllib.parse import parse_qs, urlparse

import httpx
import pytest

from app.content import wiki
from app.content.wiki import USER_AGENT, Article, WikiClient, WikiError, strip_trailing_sections


def _wiki_json(page: dict[str, object]) -> dict[str, object]:
    return {"batchcomplete": True, "query": {"pages": [page]}}


async def test_fetch_success_params_headers_and_url() -> None:
    captured: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        captured.append(request)
        return httpx.Response(
            200,
            json=_wiki_json(
                {
                    "pageid": 42,
                    "title": "Giant squid",
                    "extract": "The giant squid is a deep-ocean dwelling squid.\n\n== Biology ==\nLarge eyes.",
                    "revisions": [{"revid": 123456789}],
                    "pageprops": {"wikibase_item": "Q123"},
                }
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WikiClient(http=http, min_interval=0)
        article = await client.fetch("giant squid", lang="en")

    assert article == Article(
        lang="en",
        title="Giant squid",
        oldid=123456789,
        url="https://en.wikipedia.org/w/index.php?title=Giant+squid&oldid=123456789",
        text="The giant squid is a deep-ocean dwelling squid.\n\n== Biology ==\nLarge eyes.",
    )
    assert len(captured) == 1
    req = captured[0]
    assert req.headers["user-agent"] == USER_AGENT
    assert req.url.host == "en.wikipedia.org"
    assert req.url.path == "/w/api.php"
    params = dict(req.url.params)
    assert params["action"] == "query"
    assert params["prop"] == "extracts|revisions|pageprops"
    assert params["explaintext"] == "1"
    assert params["rvprop"] == "ids"
    assert params["redirects"] == "1"
    assert params["format"] == "json"
    assert params["formatversion"] == "2"
    assert params["titles"] == "giant squid"

    parsed = urlparse(article.url)
    assert parsed.scheme == "https"
    assert parsed.netloc == "en.wikipedia.org"
    assert parsed.path == "/w/index.php"
    assert "_" not in article.url.split("title=")[1].split("&")[0]
    assert parse_qs(parsed.query) == {"title": ["Giant squid"], "oldid": ["123456789"]}


async def test_fetch_missing_returns_none() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json=_wiki_json({"title": "NoSuchPage", "missing": True}))

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WikiClient(http=http, min_interval=0)
        assert await client.fetch("NoSuchPage") is None


async def test_fetch_disambiguation_returns_none() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_wiki_json(
                {
                    "pageid": 99,
                    "title": "Mercury",
                    "extract": "Mercury may refer to...",
                    "revisions": [{"revid": 555}],
                    "pageprops": {"disambiguation": ""},
                }
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WikiClient(http=http, min_interval=0)
        assert await client.fetch("Mercury") is None


async def test_fetch_retries_429_with_retry_after_and_backoff(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr(wiki.asyncio, "sleep", fake_sleep)

    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            return httpx.Response(429, headers={"Retry-After": "3"})
        if attempts == 2:
            return httpx.Response(503)
        return httpx.Response(
            200,
            json=_wiki_json(
                {
                    "title": "Octopus",
                    "extract": "Octopuses have three hearts.",
                    "revisions": [{"revid": 777}],
                }
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WikiClient(http=http, min_interval=0)
        article = await client.fetch("Octopus")

    assert article is not None
    assert article.oldid == 777
    assert attempts == 3
    assert sleeps == [3.0, 10.0]


async def test_fetch_exhausts_three_retries_and_raises(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []

    async def fake_sleep(seconds: float) -> None:
        sleeps.append(seconds)

    monkeypatch.setattr(wiki.asyncio, "sleep", fake_sleep)

    attempts = 0

    def handler(request: httpx.Request) -> httpx.Response:
        nonlocal attempts
        attempts += 1
        return httpx.Response(429)

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WikiClient(http=http, min_interval=0)
        with pytest.raises(WikiError):
            await client.fetch("Octopus")

    assert attempts == 4  # 1 ilk deneme + 3 yeniden deneme
    assert sleeps == [5.0, 10.0, 20.0]


@pytest.mark.parametrize(
    "heading",
    [
        "See also",
        "References",
        "Notes",
        "Explanatory notes",
        "Citations",
        "Further reading",
        "External links",
        "Bibliography",
        "Sources",
    ],
)
def test_strip_trailing_sections_cuts_heading_and_everything_after(heading: str) -> None:
    raw = (
        "Intro paragraph.\n\n"
        "== History ==\n"
        "Relevant historical fact.\n\n"
        f"== {heading} ==\n"
        "Noise item 1\n\n"
        "== Later Section ==\n"
        "Should also be removed."
    )
    cleaned = strip_trailing_sections(raw)
    assert cleaned == "Intro paragraph.\n\n== History ==\nRelevant historical fact."


async def test_fetch_trims_trailing_sections_and_supports_turkish_url() -> None:
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_wiki_json(
                {
                    "title": "Kızıl Gezegen",
                    "extract": "Mars Güneş Sistemi'nin dördüncü gezegenidir.\n\n== References ==\n1. NASA",
                    "revisions": [{"revid": 9001}],
                }
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WikiClient(http=http, min_interval=0)
        article = await client.fetch("Kızıl Gezegen", lang="tr")

    assert article is not None
    assert article.lang == "tr"
    assert article.text == "Mars Güneş Sistemi'nin dördüncü gezegenidir."
    assert article.url.startswith("https://tr.wikipedia.org/w/index.php?title=")
    assert article.url.endswith("&oldid=9001")
    assert parse_qs(urlparse(article.url).query) == {
        "title": ["Kızıl Gezegen"],
        "oldid": ["9001"],
    }


async def test_min_interval_paces_consecutive_requests(monkeypatch: pytest.MonkeyPatch) -> None:
    sleeps: list[float] = []
    now = 100.0

    def fake_monotonic() -> float:
        return now

    async def fake_sleep(seconds: float) -> None:
        nonlocal now
        sleeps.append(seconds)
        now += seconds

    monkeypatch.setattr(wiki.time, "monotonic", fake_monotonic)
    monkeypatch.setattr(wiki.asyncio, "sleep", fake_sleep)

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json=_wiki_json(
                {"title": "Venus", "extract": "Hot planet.", "revisions": [{"revid": 10}]}
            ),
        )

    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
        client = WikiClient(http=http, min_interval=1.5)
        await client.fetch("Venus")
        now += 0.5
        await client.fetch("Venus")

    assert sleeps == [pytest.approx(1.0)]
