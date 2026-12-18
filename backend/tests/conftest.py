"""Test fikstürleri: gerçek PostgreSQL (testcontainers), her test sonrası temiz tablolar.

Sırlar koda yazılmaz: JWT anahtarları her test oturumunda rastgele üretilir.
"""

import base64
import json
import os
import secrets
from collections.abc import AsyncIterator, Iterator

import pytest
from testcontainers.community.postgres import PostgresContainer

_PG_IMAGE = "postgres:16-alpine"


def _set_test_env(db_url: str) -> None:
    os.environ["APP_ENV"] = "test"
    os.environ["DATABASE_URL"] = db_url
    os.environ["JWT_KEYS"] = json.dumps({"t1": base64.b64encode(secrets.token_bytes(64)).decode()})
    os.environ["JWT_CURRENT_KID"] = "t1"
    os.environ["RATE_LIMIT_ENABLED"] = "false"
    os.environ.pop("ADMIN_API_KEY_HASH", None)
    os.environ.pop("ANTHROPIC_API_KEY", None)


@pytest.fixture(scope="session")
def pg_url() -> Iterator[str]:
    with PostgresContainer(_PG_IMAGE, driver="asyncpg") as pg:
        url = pg.get_connection_url()
        _set_test_env(url)
        yield url


@pytest.fixture(scope="session")
def migrated(pg_url: str) -> str:
    from alembic.config import Config

    from alembic import command

    here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    cfg = Config(os.path.join(here, "alembic.ini"))
    cfg.set_main_option("script_location", os.path.join(here, "alembic"))
    cfg.set_main_option("sqlalchemy.url", pg_url)
    cfg.attributes["configure_logger"] = False
    command.upgrade(cfg, "head")
    return pg_url


@pytest.fixture(scope="session")
def app(migrated: str):  # type: ignore[no-untyped-def]
    from app.config import get_settings
    from app.db import get_engine, get_sessionmaker

    get_settings.cache_clear()
    get_engine.cache_clear()
    get_sessionmaker.cache_clear()
    from app.main import create_app

    return create_app()


@pytest.fixture
async def client(app) -> AsyncIterator["httpx.AsyncClient"]:  # type: ignore[no-untyped-def,name-defined]  # noqa: F821
    import httpx

    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="https://testserver") as c:
        yield c


@pytest.fixture
async def session(app):  # type: ignore[no-untyped-def]
    from app.db import get_sessionmaker

    async with get_sessionmaker()() as s:
        yield s


@pytest.fixture(autouse=True)
async def _clean_tables(request: pytest.FixtureRequest) -> AsyncIterator[None]:
    yield
    if "app" not in request.fixturenames:
        return
    from sqlalchemy import text

    from app.db import get_engine
    from app.models import Base

    names = ", ".join(f'"{t.name}"' for t in Base.metadata.sorted_tables)
    if names:
        async with get_engine().begin() as conn:
            await conn.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))
