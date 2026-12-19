"""FastAPI uygulaması."""

from fastapi import APIRouter, FastAPI
from slowapi import _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded

from app.api import admin, auth, guests, health, keys, me, sets, share, tables
from app.config import get_settings
from app.ratelimit import limiter

API_PREFIX = "/api/v1"


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Günün Yalanı API",
        version="0.1.0",
        docs_url=None if settings.is_production else "/api/docs",
        redoc_url=None,
        openapi_url=None if settings.is_production else "/api/openapi.json",
    )
    limiter.enabled = settings.rate_limit_enabled
    app.state.limiter = limiter
    app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)  # type: ignore[arg-type]

    v1 = APIRouter(prefix=API_PREFIX)
    for module in (health, auth, guests, me, keys, sets, tables, admin, share):
        v1.include_router(module.router)
    app.include_router(v1)
    return app


app = create_app()
